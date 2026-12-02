"""HTTP entrypoint for the `pipeline` Vercel service (internal: reached by `web` through the PIPELINE_URL binding).

Serves live versioned search over the committed corpus (corpus/{eu,intl,cz,de}/*.jsonl, same roots as
`cherenkov export-corpus` without fixtures). Response shape matches web's /api/search.

Local: `uv run uvicorn main:app --reload` (from pipeline/), or `vercel dev` from the repo root.
"""

from __future__ import annotations

import sys
from datetime import date
from functools import cache
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

PIPELINE = Path(__file__).resolve().parent
sys.path.insert(0, str(PIPELINE / "src"))  # Vercel installs dependencies, not necessarily this package

from cherenkov.corpus import Corpus
from cherenkov.schemas import Jurisdiction

app = FastAPI(title="Cherenkov pipeline", docs_url=None, redoc_url=None)


@cache
def corpus() -> Corpus:
    roots = [PIPELINE / "corpus" / j for j in ("eu", "intl", "cz", "de")]
    return Corpus.load(*[r for r in roots if r.exists()])


@app.get("/health")
def health() -> dict:
    return {"ok": True, "provisions": len(corpus().provisions)}


@app.get("/search")
def search(
    q: Annotated[str, Query(min_length=1)],
    jurisdiction: str = "CZ,DE,EU,INTL",
    as_of: date | None = None,
    k: Annotated[int, Query(ge=1, le=20)] = 5,
) -> dict:
    try:
        wanted = [Jurisdiction(j.strip()) for j in jurisdiction.split(",") if j.strip()]
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    day = as_of or date.today()
    hits = corpus().search(q, wanted, day, k)
    return {
        "as_of": day.isoformat(),
        "hits": [
            {"provision": h.provision.model_dump(mode="json"), "score": h.score, "citation": h.citation}
            for h in hits
        ],
    }
