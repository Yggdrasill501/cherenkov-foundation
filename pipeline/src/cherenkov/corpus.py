"""Versioned corpus + `search(query, jurisdiction, as_of, k)`.

Keyword scoring only for now (BM25). Embeddings get added as a second score once the Nebius
embedding model is confirmed (docs/nebius.md); the as_of filter stays the first step either way.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from itertools import pairwise
from pathlib import Path

from .schemas import Jurisdiction, Provision

_TOKEN = re.compile(r"\w+", re.UNICODE)


def _tokens(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN.findall(text)]


@dataclass(frozen=True)
class Hit:
    provision: Provision
    score: float

    @property
    def citation(self) -> str:
        return self.provision.citation()


class Corpus:
    def __init__(self, provisions: list[Provision]):
        self.provisions = provisions
        self._check_no_overlapping_versions()

    @classmethod
    def load(cls, *paths: Path) -> Corpus:
        provisions: list[Provision] = []
        for path in paths:
            files = sorted(path.rglob("*.jsonl")) if path.is_dir() else [path]
            for f in files:
                for line in f.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        provisions.append(Provision.model_validate_json(line))
        return cls(provisions)

    def _check_no_overlapping_versions(self) -> None:
        by_key: dict[str, list[Provision]] = {}
        for p in self.provisions:
            by_key.setdefault(p.key, []).append(p)
        for key, versions in by_key.items():
            versions.sort(key=lambda p: p.valid_from)
            for a, b in pairwise(versions):
                if a.valid_to is None or a.valid_to > b.valid_from:
                    raise ValueError(f"overlapping versions for {key}: {a.valid_from} and {b.valid_from}")

    def valid_on(self, as_of: date, jurisdictions: set[Jurisdiction] | None = None) -> list[Provision]:
        return [
            p
            for p in self.provisions
            if p.valid_on(as_of) and (jurisdictions is None or p.jurisdiction in jurisdictions)
        ]

    def search(
        self,
        query: str,
        jurisdiction: Jurisdiction | list[Jurisdiction],
        as_of: date,
        k: int = 5,
    ) -> list[Hit]:
        wanted = {jurisdiction} if isinstance(jurisdiction, Jurisdiction) else set(jurisdiction)
        pool = self.valid_on(as_of, wanted)
        if not pool:
            return []
        docs = [_tokens(f"{p.act_title} {p.provision_id} {p.text}") for p in pool]
        avg_len = sum(map(len, docs)) / len(docs)
        df = Counter(t for d in docs for t in set(d))
        q = _tokens(query)
        k1, b = 1.5, 0.75
        hits = []
        for p, d in zip(pool, docs):
            tf = Counter(d)
            score = 0.0
            for t in q:
                if t not in tf:
                    continue
                idf = math.log(1 + (len(docs) - df[t] + 0.5) / (df[t] + 0.5))
                score += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(d) / avg_len))
            if score > 0:
                hits.append(Hit(p, score))
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:k]

    def export_snapshot(self, out: Path) -> int:
        """Write every version (with validity dates) for the web app. The web app filters by as_of itself."""
        out.parent.mkdir(parents=True, exist_ok=True)
        data = [json.loads(p.model_dump_json()) for p in self.provisions]
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        return len(data)
