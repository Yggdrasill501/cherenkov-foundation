"""Turn validated examples into fine-tuning files: data/train_<cc>.jsonl + data/eval_<cc>.jsonl (+ .meta.json).

    uv run python datagen/build_train.py --cc de [--eval-fraction 0.15] [--seed 0] [--include-mock]

Format (docs/nebius.md, checked 2026-12-02): conversational JSONL, one `{"messages": [...]}` per line, last
message = assistant. Agent trajectories also carry a per-example `tools` array, assistant `tool_calls` and
`role: "tool"` messages, ending in a natural-language assistant answer. All of that lives in `to_chat_example`;
adapt only that function if the provider format changes.

Mock (dry-run) examples are included only if there are no live examples, or with --include-mock. The meta file
records `contains_mock` / `corpus_is_fixture`; `adapters/train_nebius.py` refuses to upload such files.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from datagen.common import (
    CC_TO_JURISDICTION,
    DATA_DIR,
    SYNTH_DIR,
    messages_tokens,
    read_jsonl,
    rel,
    write_jsonl,
)

_MESSAGE_KEYS = ("role", "content", "tool_calls", "tool_call_id")


def to_chat_example(messages: list[dict], tools: list[dict] | None = None) -> dict:
    """THE format conversion (OpenAI / Nebius conversational format). Keep every provider detail here.

    - roles: system, user, assistant, tool; the last message must be an assistant answer without tool calls
    - assistant tool calls: {"id", "type": "function", "function": {"name", "arguments": <JSON string>}}
    - tool results: {"role": "tool", "tool_call_id", "content": <JSON string>}
    - `tools`: per-example list of JSON-Schema function definitions (only for tool-use examples)
    """
    out_msgs = []
    for m in messages:
        msg = {k: m[k] for k in _MESSAGE_KEYS if k in m and m[k] is not None}
        if msg["role"] == "assistant" and "tool_calls" in msg and not msg["tool_calls"]:
            del msg["tool_calls"]
        msg.setdefault("content", "")
        out_msgs.append(msg)
    last = out_msgs[-1]
    if last["role"] != "assistant" or last.get("tool_calls") or not last["content"].strip():
        raise ValueError("last message must be a natural-language assistant answer")
    example: dict = {"messages": out_msgs}
    if tools:
        example["tools"] = tools
    return example


def split(rows: list[dict], eval_fraction: float, seed: int) -> tuple[list[dict], list[dict]]:
    """Seeded split, stratified by task type; at least one eval example when there are >= 2 examples."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in sorted(rows, key=lambda r: r["id"]):
        groups[r["task_type"]].append(r)
    rng = random.Random(seed)
    train, ev = [], []
    for task in sorted(groups):
        g = groups[task]
        rng.shuffle(g)
        n_eval = round(len(g) * eval_fraction)
        ev += g[:n_eval]
        train += g[n_eval:]
    if not ev and len(train) >= 2:
        ev.append(train.pop(rng.randrange(len(train))))
    return train, ev


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cc", required=True, choices=sorted(CC_TO_JURISDICTION))
    ap.add_argument("--input", type=Path, default=None, help="default: data/synthetic/<cc>/validated.jsonl")
    ap.add_argument("--eval-fraction", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--include-mock", action="store_true", help="keep mock examples even if live ones exist")
    ap.add_argument("--out-dir", type=Path, default=DATA_DIR)
    args = ap.parse_args(argv)

    src = args.input or SYNTH_DIR / args.cc / "validated.jsonl"
    if not src.exists():
        print(f"{rel(src)} not found; run datagen/validate.py first")
        return 1
    rows = list(read_jsonl(src))
    live = [r for r in rows if not r["teacher"].get("mock")]
    if live and not args.include_mock:
        rows = live
    contains_mock = any(r["teacher"].get("mock") for r in rows)
    fixture = any(r.get("corpus", {}).get("is_fixture") for r in rows)

    train, ev = split(rows, args.eval_fraction, args.seed)
    out_train = args.out_dir / f"train_{args.cc}.jsonl"
    out_eval = args.out_dir / f"eval_{args.cc}.jsonl"
    train_ex = [to_chat_example(r["messages"], r.get("tools")) for r in train]
    eval_ex = [to_chat_example(r["messages"], r.get("tools")) for r in ev]
    write_jsonl(out_train, train_ex)
    write_jsonl(out_eval, eval_ex)

    def count(rs: list[dict]) -> dict:
        c: dict[str, int] = defaultdict(int)
        for r in rs:
            c[r["task_type"]] += 1
        return dict(sorted(c.items()))

    meta = {
        "cc": args.cc,
        "format": "openai-chat-jsonl (messages [+ tools])",
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": rel(src),
        "seed": args.seed,
        "eval_fraction": args.eval_fraction,
        "n_train": len(train_ex),
        "n_eval": len(eval_ex),
        "train_by_task": count(train),
        "eval_by_task": count(ev),
        "trajectories_train": sum(1 for e in train_ex if "tools" in e),
        "trajectories_eval": sum(1 for e in eval_ex if "tools" in e),
        "approx_tokens_train": sum(messages_tokens(e["messages"]) for e in train_ex),
        "approx_tokens_eval": sum(messages_tokens(e["messages"]) for e in eval_ex),
        "contains_mock": contains_mock,
        "corpus_is_fixture": fixture,
    }
    (args.out_dir / f"train_{args.cc}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"wrote {rel(out_train)} ({len(train_ex)}), {rel(out_eval)} ({len(eval_ex)})")
    if contains_mock or fixture:
        print("WARNING: these files contain mock and/or fixture-corpus examples: pipeline test only, NOT for "
              "training. adapters/train_nebius.py will refuse to upload them.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
