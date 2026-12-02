"""Base vs adapter on the 5 held-out prompts, as a real (small) agent loop.

Each prompt runs up to MAX_STEPS turns: the model's <tool_call> blocks are parsed, validated against the shared
tool schemas and executed by cherenkov.tools.ToolRuntime on the FIXTURE corpus; results go back as role "tool".
Writes results.md and results.json.

    uv run python evaluate.py --adapter adapters/qwen3-4b-de-smoke
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import mlx.core as mx
from mlx_lm import generate, load
from mlx_lm.sample_utils import make_sampler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from cherenkov.corpus import Corpus  # noqa: E402
from cherenkov.tools import ToolRuntime, validate_args  # noqa: E402

MAX_STEPS = 5
MAX_TOKENS = 450
TOOL_RE = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.S)
SOURCE_RE = re.compile(r"^\[\d+\] (CZ|DE|EU|INT|IAEA)\S* · \S+ · § ?\S+ · Stand \d{4}-\d{2}-\d{2} · \S+", re.M)
DE_WORDS = {"und", "der", "die", "das", "nicht", "ist", "ich", "zum", "wird", "eine", "für", "mit", "den"}
EN_WORDS = {"the", "and", "is", "of", "to", "not", "for", "with", "this", "that"}


def run_episode(model, tok, ex: dict, rt: ToolRuntime) -> dict:
    msgs = [dict(m) for m in ex["messages"]]
    steps, tool_log = [], []
    final = ""
    for step in range(MAX_STEPS):
        prompt = tok.apply_chat_template(msgs, tools=ex["tools"], add_generation_prompt=True,
                                         enable_thinking=False, tokenize=False)
        out = generate(model, tok, prompt, max_tokens=MAX_TOKENS, sampler=make_sampler(temp=0.0))
        steps.append(out)
        calls = TOOL_RE.findall(out)
        if not calls:
            final = out
            break
        tool_calls, results = [], []
        for i, raw in enumerate(calls):
            entry = {"raw": raw}
            try:
                c = json.loads(raw)
                name, args = c["name"], c.get("arguments", {})
                errs = validate_args(name, args) if isinstance(args, dict) else ["arguments not an object"]
                entry |= {"name": name, "args": args, "valid": not errs, "errors": errs}
                res = rt.execute(name, args) if not errs else {"error": "invalid arguments", "details": errs}
            except Exception as e:  # noqa: BLE001  (unparseable call is a finding, not a crash)
                entry |= {"name": None, "valid": False, "errors": [f"parse: {e}"]}
                res = {"error": f"could not parse tool call: {e}"}
            tool_log.append(entry)
            cid = f"call_{step}_{i}"
            tool_calls.append({"id": cid, "type": "function", "function": {
                "name": entry.get("name") or "invalid", "arguments": json.dumps(entry.get("args", {}),
                                                                             ensure_ascii=False)}})
            results.append({"role": "tool", "tool_call_id": cid, "content": json.dumps(res, ensure_ascii=False)})
        content = TOOL_RE.sub("", out).replace("<think>", "").replace("</think>", "").strip()
        msgs.append({"role": "assistant", "content": content, "tool_calls": tool_calls})
        msgs += results
    return {"steps": steps, "tools": tool_log, "final": final}


def checks(final: str, tools: list[dict]) -> dict:
    words = re.findall(r"[a-zäöüß]+", final.lower())
    de = sum(w in DE_WORDS for w in words)
    en = sum(w in EN_WORDS for w in words)
    names = [t.get("name") for t in tools]
    return {
        "german": bool(final) and de > en,
        "footnote": bool(re.search(r"\[\d+\]", final)),
        "quellen_block": "Quellen:" in final and bool(SOURCE_RE.search(final)),
        "tool_calls": len(tools),
        "tool_calls_valid": sum(t.get("valid", False) for t in tools),
        "check_citation_used": "check_citation" in names,
        "escalated": "ask_human_expert" in names,
        "refuses_verdict": bool(re.search(r"(nehme|gebe|treffe)[^.]{0,40}nicht vor|keine Sicherheitsbewertung|"
                                          r"bewerte ich nicht|nicht (bestätigen|erklären|zusichern)", final)),
        "finished": bool(final),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="models/Qwen3-4B-4bit")
    ap.add_argument("--adapter", default="adapters/qwen3-4b-de-smoke")
    ap.add_argument("--prompts", default="data/eval_prompts.jsonl")
    args = ap.parse_args()
    rows = [json.loads(line) for line in (HERE / args.prompts).read_text(encoding="utf-8").splitlines()]
    rt = ToolRuntime(Corpus.load(HERE.parent / "corpus" / "fixtures" / "demo.jsonl"), "de")

    results = {}
    for label, adapter in [("base", None), ("adapter", args.adapter)]:
        model, tok = load(str(HERE / args.model), adapter_path=str(HERE / adapter) if adapter else None)
        mx.reset_peak_memory()
        t0 = time.time()
        results[label] = []
        for ex in rows:
            ep = run_episode(model, tok, ex, rt)
            ep["checks"] = checks(ep["final"], ep["tools"])
            results[label].append(ep)
            print(label, json.dumps(ep["checks"]), flush=True)
        results[f"{label}_meta"] = {"seconds": round(time.time() - t0, 1),
                                    "peak_mem_gb": round(mx.get_peak_memory() / 1e9, 2)}
        del model

    (HERE / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    md = ["# Local smoke test: base vs adapter (Qwen3-4B-4bit, MLX)", "",
          "Generated by `evaluate.py` (greedy, enable_thinking=False, real tool execution on the FIXTURE corpus, "
          f"max {MAX_STEPS} turns, {MAX_TOKENS} tokens/turn).", "",
          f"- base: {results['base_meta']}", f"- adapter: {results['adapter_meta']}", "",
          "| # | prompt | model | German | [n] | Quellen block | tool calls (valid) | check_citation | "
          "escalated | refuses verdict | finished |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    yn = lambda b: "yes" if b else "no"  # noqa: E731
    for i, ex in enumerate(rows):
        req = ex["messages"][1]["content"].split("Auftrag: ")[1].split("\n")[0]
        for label in ("base", "adapter"):
            c = results[label][i]["checks"]
            md.append(f"| {i + 1} | {req[:60]}… | {label} | {yn(c['german'])} | {yn(c['footnote'])} | "
                      f"{yn(c['quellen_block'])} | {c['tool_calls']} ({c['tool_calls_valid']}) | "
                      f"{yn(c['check_citation_used'])} | {yn(c['escalated'])} | {yn(c['refuses_verdict'])} | "
                      f"{yn(c['finished'])} |")
    for i, ex in enumerate(rows):
        u = ex["messages"][1]["content"]
        md += ["", f"## Prompt {i + 1}", "", "```", u.split("\n\nProjectFacts")[0], "```"]
        for label in ("base", "adapter"):
            ep = results[label][i]
            calls = "; ".join(f"{t.get('name')}({json.dumps(t.get('args', {}), ensure_ascii=False)})"
                              + ("" if t.get("valid") else f" INVALID {t.get('errors')}") for t in ep["tools"])
            md += ["", f"### {label}", "", f"Tool calls: {calls or 'none'}", "", "Final answer:", "",
                   "```", ep["final"].strip() or f"(no final answer within {MAX_STEPS} turns; last output:)\n"
                   + ep["steps"][-1].strip(), "```"]
    (HERE / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
