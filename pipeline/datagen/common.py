"""Paths, corpus loading, env loading, approximate token counting, JSONL helpers."""

from __future__ import annotations

import hashlib
import json
import math
import os
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from cherenkov.corpus import Corpus
from cherenkov.schemas import Jurisdiction

PIPELINE = Path(__file__).resolve().parents[1]
REPO = PIPELINE.parent
CORPUS_DIR = PIPELINE / "corpus"
REAL_CORPUS_DIRS = ("eu", "intl", "cz", "de")
FIXTURES_DIR = CORPUS_DIR / "fixtures"
DATA_DIR = PIPELINE / "data"
SYNTH_DIR = DATA_DIR / "synthetic"
ADAPTERS_DIR = PIPELINE / "adapters"

# country code (CLI, file names) -> target authority / output language
CC_TO_JURISDICTION = {"de": Jurisdiction.DE, "cz": Jurisdiction.CZ}
OUTPUT_LANGUAGE = {Jurisdiction.DE: "de", Jurisdiction.CZ: "cs"}

# Hard cap from CLAUDE.md: fine-tuning context is 8k, keep every example under ~6k tokens.
MAX_EXAMPLE_TOKENS = 6000

# Approximate tokenizer. We do not ship a real tokenizer (the base model is not fixed yet, docs/nebius.md).
# BPE tokenizers of Qwen/Mistral-class models average roughly 3.5-4 characters per token on German prose
# and ~2.8-3.2 on Czech (diacritics split more often); JSON punctuation is denser. Dividing characters by
# 3.0 therefore over-estimates German and is about right for Czech and JSON, which is the safe direction
# for a hard context cap. Replace with the base model's tokenizer once it is chosen.
CHARS_PER_TOKEN = 3.0


def approx_tokens(text: str) -> int:
    return math.ceil(len(text) / CHARS_PER_TOKEN)


def messages_tokens(messages: Iterable[dict]) -> int:
    # +4 per message for role / separators of a chat template (approximation); tool calls count too
    return sum(approx_tokens(m.get("content") or "")
               + (approx_tokens(json.dumps(m["tool_calls"], ensure_ascii=False)) if m.get("tool_calls") else 0)
               + 4 for m in messages)


@dataclass(frozen=True)
class LoadedCorpus:
    corpus: Corpus
    is_fixture: bool
    roots: tuple[Path, ...]

    @cached_property
    def fingerprint(self) -> str:
        """Changes whenever any provision version changes (tool results are re-executed against the corpus)."""
        h = hashlib.sha1()
        for p in sorted(self.corpus.provisions, key=lambda p: (p.key, p.valid_from)):
            h.update(p.model_dump_json(exclude={"retrieved_at"}).encode())
        return h.hexdigest()[:16]

    def describe(self) -> str:
        names = ", ".join(str(r.relative_to(PIPELINE)) for r in self.roots)
        kind = "FIXTURE corpus (not law, for development only)" if self.is_fixture else "real corpus"
        return f"{kind}: {len(self.corpus.provisions)} provision versions from {names}"


def _has_jsonl(path: Path) -> bool:
    return path.is_dir() and any(path.rglob("*.jsonl"))


def load_corpus(mode: str = "auto") -> LoadedCorpus:
    """mode: 'auto' (real corpus dirs that contain JSONL, else fixtures) | 'real' | 'fixtures'."""
    real = tuple(CORPUS_DIR / d for d in REAL_CORPUS_DIRS if _has_jsonl(CORPUS_DIR / d))
    if mode == "fixtures" or (mode == "auto" and not real):
        return LoadedCorpus(Corpus.load(FIXTURES_DIR), True, (FIXTURES_DIR,))
    if not real:
        raise SystemExit("no real corpus found under pipeline/corpus/{eu,intl,cz,de}; use --corpus fixtures")
    return LoadedCorpus(Corpus.load(*real), False, real)


def load_env() -> None:
    """Load repo-root .env into os.environ (existing env wins). Never prints values."""
    from dotenv import load_dotenv

    load_dotenv(REPO / ".env", override=False)


def env_status(name: str) -> str:
    """'set' / 'missing' (for keys: never the value)."""
    return "set" if os.environ.get(name) else "missing"


def read_jsonl(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def write_jsonl(path: Path, rows: Iterable[dict]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    return n


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(PIPELINE))
    except ValueError:
        return str(path)
