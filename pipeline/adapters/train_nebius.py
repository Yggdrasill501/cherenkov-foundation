"""Upload train/eval files and create a LoRA fine-tuning job on Nebius Token Factory (OpenAI-compatible API).

    uv run python adapters/train_nebius.py create --cc de            # prints the estimate, refuses
    uv run python adapters/train_nebius.py create --cc de --yes      # uploads + creates the job (spends money)
    uv run python adapters/train_nebius.py status --cc de [--job-id ftjob-...]

Config: adapters/<cc>/config.json (base_model, suffix, hyperparameters, train/eval file paths).
Env (repo-root .env): NEBIUS_BASE_URL, NEBIUS_API_KEY. The key is never printed.
Refuses to upload files whose meta (data/train_<cc>.meta.json) says they contain mock or fixture-corpus data.
Created jobs are appended to adapters/<cc>/jobs.jsonl.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from datagen.common import (
    ADAPTERS_DIR,
    CC_TO_JURISDICTION,
    PIPELINE,
    approx_tokens,
    env_status,
    load_env,
    read_jsonl,
    rel,
)


def load_config(cc: str) -> dict:
    path = ADAPTERS_DIR / cc / "config.json"
    if not path.exists():
        raise SystemExit(f"missing {rel(path)}")
    return json.loads(path.read_text(encoding="utf-8"))


def example_tokens(example: dict) -> int:
    """Approximate tokens of one training example as the chat template sees it (messages + tools)."""
    n = 0
    for m in example["messages"]:
        n += approx_tokens(m.get("content") or "") + 4
        if m.get("tool_calls"):
            n += approx_tokens(json.dumps(m["tool_calls"], ensure_ascii=False))
    if example.get("tools"):
        n += approx_tokens(json.dumps(example["tools"], ensure_ascii=False))
    return n


def file_stats(path: Path) -> tuple[int, int, int]:
    """(examples, total approx tokens, max approx tokens per example)."""
    toks = [example_tokens(e) for e in read_jsonl(path)]
    return len(toks), sum(toks), max(toks, default=0)


def _client():
    from openai import OpenAI

    load_env()
    missing = [k for k in ("NEBIUS_BASE_URL", "NEBIUS_API_KEY") if not os.environ.get(k)]
    if missing:
        raise SystemExit(f"missing env {missing} (repo-root .env)")
    return OpenAI(base_url=os.environ["NEBIUS_BASE_URL"], api_key=os.environ["NEBIUS_API_KEY"])


def create(args: argparse.Namespace) -> int:
    cfg = load_config(args.cc)
    train = PIPELINE / cfg["train_file"]
    ev = PIPELINE / cfg["eval_file"] if cfg.get("eval_file") else None
    for p in (train, ev):
        if p is not None and not p.exists():
            print(f"missing {rel(p)}: run datagen/build_train.py --cc {args.cc}")
            return 1
    meta_path = train.with_name(f"train_{args.cc}.meta.json")
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}

    hp = cfg.get("hyperparameters", {})
    epochs = int(hp.get("n_epochs", 3))
    n_train, tok_train, max_train = file_stats(train)
    n_eval, tok_eval, max_eval = file_stats(ev) if ev else (0, 0, 0)
    print(f"config: {rel(ADAPTERS_DIR / args.cc / 'config.json')}  base_model={cfg['base_model']}  "
          f"suffix={cfg.get('suffix')}")
    print(f"hyperparameters: {json.dumps(hp)}")
    print(f"train: {n_train} examples, ~{tok_train:,} tokens (max ~{max_train:,}/example)  "
          f"eval: {n_eval} examples, ~{tok_eval:,} tokens")
    print(f"ESTIMATED TRAINING TOKENS: ~{tok_train * epochs:,} (train tokens x {epochs} epochs, approximate "
          f"tokenizer; eval adds ~{tok_eval * epochs:,} forward-only tokens). Cost = tokens x the console's "
          f"per-1M rate for {cfg['base_model']} (not public; see docs/nebius.md).")
    ctx = int(hp.get("context_length", 8192))
    if max(max_train, max_eval) > ctx:
        print(f"refusing: an example (~{max(max_train, max_eval)} tokens) exceeds context_length {ctx}")
        return 2

    problems = []
    if cfg["base_model"].startswith("TBD"):
        problems.append("base_model is a placeholder")
    if not meta:
        problems.append(f"{rel(meta_path)} missing (build files with datagen/build_train.py)")
    if meta.get("contains_mock"):
        problems.append("training file contains MOCK (dry-run) examples")
    if meta.get("corpus_is_fixture"):
        problems.append("training file was generated on the FIXTURE corpus")
    if hp.get("lora") is not True:
        problems.append("hyperparameters.lora must be true (Nebius default is false = full fine-tune)")
    if problems:
        print("refusing: " + "; ".join(problems))
        return 2
    if not args.yes:
        print("refusing: creating a fine-tuning job spends money. Re-run with --yes after checking the estimate.")
        return 2

    client = _client()
    print(f"env: NEBIUS_BASE_URL {env_status('NEBIUS_BASE_URL')}, NEBIUS_API_KEY {env_status('NEBIUS_API_KEY')}")
    with train.open("rb") as f:
        train_file = client.files.create(file=f, purpose="fine-tune")
    print(f"uploaded {rel(train)} -> {train_file.id}")
    eval_id = None
    if ev:
        with ev.open("rb") as f:
            eval_id = client.files.create(file=f, purpose="fine-tune").id
        print(f"uploaded {rel(ev)} -> {eval_id}")
    kwargs = {"model": cfg["base_model"], "training_file": train_file.id, "hyperparameters": hp}
    if eval_id:
        kwargs["validation_file"] = eval_id
    if cfg.get("suffix"):
        kwargs["suffix"] = cfg["suffix"]
    if cfg.get("seed") is not None:
        kwargs["seed"] = cfg["seed"]
    job = client.fine_tuning.jobs.create(**kwargs)
    print(f"created job {job.id} status={job.status}")
    with (ADAPTERS_DIR / args.cc / "jobs.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"job_id": job.id, "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
                            "base_model": cfg["base_model"], "train_file": train_file.id,
                            "validation_file": eval_id, "hyperparameters": hp}) + "\n")
    return 0


def status(args: argparse.Namespace) -> int:
    from openai import OpenAIError

    job_id = args.job_id
    if not job_id:
        jobs = ADAPTERS_DIR / args.cc / "jobs.jsonl"
        if not jobs.exists():
            print(f"no job id given and {rel(jobs)} does not exist")
            return 1
        job_id = list(read_jsonl(jobs))[-1]["job_id"]
    client = _client()
    job = client.fine_tuning.jobs.retrieve(job_id)
    print(f"job {job.id}: status={job.status} model={job.model} fine_tuned_model={job.fine_tuned_model} "
          f"trained_tokens={job.trained_tokens}")
    if job.error and getattr(job.error, "message", None):
        print(f"error: {job.error.message}")
    for e in reversed(client.fine_tuning.jobs.list_events(job_id, limit=args.events).data):
        print(f"  {e.created_at} {e.level}: {e.message}")
    try:
        for c in client.fine_tuning.jobs.checkpoints.list(job_id).data:
            print(f"  checkpoint {c.fine_tuned_model_checkpoint} step={c.step_number} metrics={c.metrics}")
    except OpenAIError as e:  # checkpoints endpoint may be unavailable for some jobs
        print(f"  (checkpoints unavailable: {type(e).__name__})")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create", help="upload files + create the fine-tuning job (needs --yes)")
    c.add_argument("--cc", required=True, choices=sorted(CC_TO_JURISDICTION))
    c.add_argument("--yes", action="store_true", help="confirm spending money")
    s = sub.add_parser("status", help="show job status, recent events and checkpoints")
    s.add_argument("--cc", required=True, choices=sorted(CC_TO_JURISDICTION))
    s.add_argument("--job-id", default=None)
    s.add_argument("--events", type=int, default=10)
    args = ap.parse_args(argv)
    return create(args) if args.cmd == "create" else status(args)


if __name__ == "__main__":
    raise SystemExit(main())
