"""Generate raw synthetic examples: specs -> real retrieval / real tool runs -> teacher -> data/synthetic/<cc>/.

    uv run python datagen/generate.py --cc de --max-examples 20            # dry-run (default): mock teacher
    uv run python datagen/generate.py --cc de --max-examples 300 --live     # prints estimate, refuses
    uv run python datagen/generate.py --cc de --max-examples 300 --live --yes   # spends money

Live mode reads NEBIUS_BASE_URL, NEBIUS_API_KEY, TEACHER_MODEL from the environment / repo-root .env.
Optional price env vars for the estimate: TEACHER_PRICE_IN_PER_1M, TEACHER_PRICE_OUT_PER_1M (USD).
The key is never printed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

if __package__ in (None, ""):  # run as a file: make `datagen` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cherenkov.tools import TOOLS, ToolRuntime
from datagen.common import (
    CC_TO_JURISDICTION,
    SYNTH_DIR,
    LoadedCorpus,
    approx_tokens,
    env_status,
    load_corpus,
    load_env,
    messages_tokens,
    rel,
    write_jsonl,
)
from datagen.context import build_context, effective_spec, find_outdated
from datagen.mock_teacher import TRAJECTORY_FAULTS, mock_one_shot, pick_fault
from datagen.prompts import agent_student_messages, agent_teacher_system, teacher_messages
from datagen.scenario_specs import Perturbation, ScenarioSpec, generate_specs
from datagen.targets import TaskType
from datagen.trajectory import (
    LiveTeacherPolicy,
    MockTrajectoryPolicy,
    apply_trajectory_fault,
    run_episode,
)

EST_OUTPUT_TOKENS_ONE_SHOT = 900
EST_TURNS_TRAJECTORY = 4  # teacher calls per episode (plan/search, check, draft/escalate, answer)
EST_OUTPUT_TOKENS_PER_TURN = 400
EST_TOOL_RESULT_TOKENS_PER_TURN = 700

OUTDATED_HINT = {
    "de": " Hinweis: Der bisherige Entwurf stützt sich auf {pid} {act} in der Fassung gültig ab {valid_from}.",
    "cs": " Poznámka: dosavadní návrh vychází z {pid} {act} ve znění platném od {valid_from}.",
}


def prepare(spec: ScenarioSpec, loaded: LoadedCorpus) -> tuple[ScenarioSpec, list, dict]:
    """Attach real retrieval (one-shot) or the outdated reference (trajectory) to a spec."""
    corpus = loaded.corpus
    if spec.task_type == TaskType.agent_trajectory:
        notes: dict = {"dropped_perturbations": []}
        if Perturbation.outdated_provision_in_context in spec.perturbations:
            old = find_outdated(corpus, spec, [])
            if old is None:
                notes["dropped_perturbations"].append(Perturbation.outdated_provision_in_context.value)
                spec = spec.model_copy(update={
                    "perturbations": [p for p in spec.perturbations
                                      if p != Perturbation.outdated_provision_in_context],
                    "notes": [*spec.notes,
                              "perturbation dropped (not available in corpus): outdated_provision_in_context"]})
            else:
                ref = {"jurisdiction": old.jurisdiction.value, "act_id": old.act_id,
                       "provision_id": old.provision_id, "valid_from": old.valid_from.isoformat()}
                hint = OUTDATED_HINT[spec.language].format(pid=old.provision_id, act=old.act_id,
                                                           valid_from=ref["valid_from"])
                spec = spec.model_copy(update={"outdated_ref": ref, "request": spec.request + hint})
        return spec, [], notes
    ctx, notes = build_context(spec, corpus)
    return effective_spec(spec, ctx, notes), ctx, notes


def estimate_tokens(prepared: list[tuple[ScenarioSpec, list, dict]]) -> tuple[int, int]:
    tin = tout = 0
    tools_tokens = approx_tokens(json.dumps(TOOLS, ensure_ascii=False))
    for spec, ctx, _ in prepared:
        if spec.task_type == TaskType.agent_trajectory:
            base = approx_tokens(agent_teacher_system(spec)) + messages_tokens(agent_student_messages(spec)[1:])
            for turn in range(EST_TURNS_TRAJECTORY):  # the prompt grows every turn
                tin += base + tools_tokens + turn * (EST_OUTPUT_TOKENS_PER_TURN + EST_TOOL_RESULT_TOKENS_PER_TURN)
                tout += EST_OUTPUT_TOKENS_PER_TURN
        else:
            tin += messages_tokens(teacher_messages(spec, ctx))
            tout += EST_OUTPUT_TOKENS_ONE_SHOT
    return tin, tout


def cost_line(tin: int, tout: int) -> str:
    pin, pout = os.environ.get("TEACHER_PRICE_IN_PER_1M"), os.environ.get("TEACHER_PRICE_OUT_PER_1M")
    if pin and pout:
        return f"~${tin / 1e6 * float(pin) + tout / 1e6 * float(pout):.2f} (prices from env)"
    return ("unknown: set TEACHER_PRICE_IN_PER_1M / TEACHER_PRICE_OUT_PER_1M from the Nebius console "
            "(docs/nebius.md lists secondary-source prices)")


def record(spec, ctx, notes, loaded: LoadedCorpus, teacher: dict, **kw) -> dict:
    return {
        "id": spec.spec_id,
        "cc": spec.cc,
        "task_type": spec.task_type.value,
        "spec": json.loads(spec.model_dump_json()),
        "context": [json.loads(c.model_dump_json()) for c in ctx],
        "context_notes": notes,
        "teacher": teacher,
        "corpus": {"is_fixture": loaded.is_fixture, "roots": [rel(r) for r in loaded.roots],
                   "fingerprint": loaded.fingerprint},
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        **kw,
    }


def run_mock(prepared, loaded: LoadedCorpus) -> list[dict]:
    rows = []
    for spec, ctx, notes in prepared:
        if spec.task_type == TaskType.agent_trajectory:
            fault = pick_fault(spec.spec_id, TRAJECTORY_FAULTS)
            runtime = ToolRuntime(loaded.corpus, spec.cc)
            messages, stop = run_episode(spec, runtime, MockTrajectoryPolicy(spec, fault))
            fault = apply_trajectory_fault(messages, fault, spec, loaded.corpus)
            rows.append(record(spec, ctx, notes, loaded, {"mock": True, "model": "mock", "mock_fault": fault},
                               messages=messages, stop_reason=stop))
        else:
            text, fault = mock_one_shot(spec, ctx)
            rows.append(record(spec, ctx, notes, loaded, {"mock": True, "model": "mock", "mock_fault": fault},
                               output_text=text))
    return rows


def run_live(prepared, loaded: LoadedCorpus, model: str, temperature: float, json_mode: bool) -> list[dict]:
    from openai import OpenAI, OpenAIError

    client = OpenAI(base_url=os.environ["NEBIUS_BASE_URL"], api_key=os.environ["NEBIUS_API_KEY"])
    rows = []
    for i, (spec, ctx, notes) in enumerate(prepared, start=1):
        teacher = {"mock": False, "model": model, "temperature": temperature}
        try:
            if spec.task_type == TaskType.agent_trajectory:
                policy = LiveTeacherPolicy(client, model, spec, temperature)
                messages, stop = run_episode(spec, ToolRuntime(loaded.corpus, spec.cc), policy)
                rows.append(record(spec, ctx, notes, loaded, teacher | {"usage": policy.usage},
                                   messages=messages, stop_reason=stop))
            else:
                kwargs = {"response_format": {"type": "json_object"}} if json_mode else {}
                resp = client.chat.completions.create(model=model, messages=teacher_messages(spec, ctx),
                                                      temperature=temperature, max_tokens=2500, **kwargs)
                usage = resp.usage.model_dump() if resp.usage else None
                rows.append(record(spec, ctx, notes, loaded, teacher | {"usage": usage},
                                   output_text=resp.choices[0].message.content or ""))
        except (OpenAIError, ValueError, KeyError) as e:  # recorded; validate rejects it as generation_error
            rows.append(record(spec, ctx, notes, loaded, teacher, error=f"{type(e).__name__}: {e}"))
        print(f"  [{i}/{len(prepared)}] {spec.spec_id} {spec.task_type.value}", flush=True)
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cc", required=True, choices=sorted(CC_TO_JURISDICTION))
    ap.add_argument("--max-examples", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--corpus", choices=["auto", "real", "fixtures"], default="auto",
                    help="auto = real corpus dirs if they contain JSONL, else fixtures")
    ap.add_argument("--live", action="store_true", help="call the real teacher (default: dry-run mock)")
    ap.add_argument("--yes", action="store_true", help="confirm spending money (required with --live)")
    ap.add_argument("--allow-fixture-corpus", action="store_true", help="allow --live on the fixture corpus")
    ap.add_argument("--temperature", type=float, default=0.4)
    ap.add_argument("--json-mode", action="store_true", help="request response_format=json_object (one-shot)")
    ap.add_argument("--out-dir", type=Path, default=None)
    args = ap.parse_args(argv)

    loaded = load_corpus(args.corpus)
    print(loaded.describe())
    specs = generate_specs(args.max_examples, args.seed, args.cc)
    prepared = [prepare(s, loaded) for s in specs]
    by_task: dict[str, int] = {}
    for s, _, _ in prepared:
        by_task[s.task_type.value] = by_task.get(s.task_type.value, 0) + 1
    print(f"{len(prepared)} specs (cc={args.cc}, seed={args.seed}): {by_task}")
    converted = sum(any("converted" in n for n in s.notes) for s, _, _ in prepared)
    dropped = sum(bool(n.get("dropped_perturbations")) for _, _, n in prepared)
    print(f"  converted to cannot_verify (nothing retrieved): {converted}; perturbations dropped: {dropped}")

    out_dir = args.out_dir or SYNTH_DIR / args.cc
    if not args.live:
        rows = run_mock(prepared, loaded)
        out = out_dir / f"raw-mock-s{args.seed}.jsonl"
        n = write_jsonl(out, rows)
        faults = sum(1 for r in rows if r["teacher"].get("mock_fault"))
        print(f"DRY-RUN (mock teacher, no API calls): wrote {n} raw examples to {rel(out)} "
              f"({faults} with deliberate mock faults)")
        return 0

    load_env()
    model = os.environ.get("TEACHER_MODEL", "")
    tin, tout = estimate_tokens(prepared)
    print(f"LIVE estimate: ~{tin:,} input + ~{tout:,} output tokens (approximate tokenizer); "
          f"teacher model: {model or '(TEACHER_MODEL missing)'}")
    print(f"LIVE estimated cost: {cost_line(tin, tout)}")
    print(f"env: NEBIUS_BASE_URL {env_status('NEBIUS_BASE_URL')}, NEBIUS_API_KEY {env_status('NEBIUS_API_KEY')}, "
          f"TEACHER_MODEL {env_status('TEACHER_MODEL')}")
    if loaded.is_fixture and not args.allow_fixture_corpus:
        print("refusing: the corpus is the FIXTURE corpus (not law); live data would be useless. "
              "Ingest the real corpus or pass --allow-fixture-corpus.")
        return 2
    if not args.yes:
        print("refusing: live generation spends money. Re-run with --live --yes after checking the estimate.")
        return 2
    missing = [k for k in ("NEBIUS_BASE_URL", "NEBIUS_API_KEY", "TEACHER_MODEL") if not os.environ.get(k)]
    if missing:
        print(f"refusing: missing env {missing} (repo-root .env)")
        return 2
    rows = run_live(prepared, loaded, model, args.temperature, args.json_mode)
    out = out_dir / f"raw-live-{datetime.now(UTC).strftime('%Y%m%dT%H%M%S')}.jsonl"
    n = write_jsonl(out, rows)
    print(f"wrote {n} raw examples to {rel(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
