"""Shared helpers for the ingest scripts (stdlib only).

- `fetch()` downloads once into pipeline/corpus/raw/ (git-ignored) and records url + retrieved_at in a
  sidecar `<file>.meta.json`, so re-running an ingest script re-parses the cached raw files instead of
  hitting the portal again. Pass `--refresh` to a script to download again.
- Requests are sequential with a pause between them (be polite to the portals).
- `write_jsonl()` validates every record against `cherenkov.schemas.Provision` before writing.
"""

from __future__ import annotations

import json
import re
import sys
import time
import unicodedata
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

PIPELINE = Path(__file__).resolve().parents[2]
CORPUS = PIPELINE / "corpus"
RAW = CORPUS / "raw"

USER_AGENT = "cherenkov-corpus-ingest/0.1 (research prototype; sequential requests)"
PAUSE_S = 1.5
REFRESH = "--refresh" in sys.argv

_last_request = 0.0


def fetch(url: str, dest: Path, headers: dict[str, str] | None = None) -> tuple[bytes, str]:
    """Return (body, retrieved_at ISO string). Cached in `dest` with a `.meta.json` sidecar."""
    global _last_request
    meta = dest.with_name(dest.name + ".meta.json")
    if dest.exists() and meta.exists() and not REFRESH:
        return dest.read_bytes(), json.loads(meta.read_text())["retrieved_at"]
    wait = PAUSE_S - (time.monotonic() - _last_request)
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=120) as resp:
        body = resp.read()
        final_url = resp.geturl()
    _last_request = time.monotonic()
    retrieved_at = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(body)
    meta.write_text(json.dumps({"url": url, "final_url": final_url, "retrieved_at": retrieved_at}, indent=1))
    print(f"  fetched {url} -> {dest.relative_to(PIPELINE)} ({len(body)} bytes)")
    return body, retrieved_at


def clean_ws(text: str) -> str:
    """Normalise whitespace only (no other change to the official wording)."""
    text = text.replace(" ", " ").replace(" ", " ").replace(" ", " ")
    lines = [re.sub(r"[ \t\r\f\v]+", " ", ln).strip() for ln in text.split("\n")]
    return "\n".join(ln for ln in lines if ln)


def compare_key(text: str) -> str:
    """Key used only to decide whether two versions of a provision have the same wording."""
    t = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+", " ", t).strip()


def write_jsonl(records: list[dict], out: Path) -> None:
    sys.path.insert(0, str(PIPELINE / "src"))
    from cherenkov.schemas import Provision  # validate against the source-of-truth model

    provs = [Provision.model_validate(r) for r in records]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for p in provs:
            f.write(p.model_dump_json() + "\n")
    print(f"wrote {out.relative_to(PIPELINE)} ({len(provs)} provision versions)")
