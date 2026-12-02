"""`uv run cherenkov <command>`"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .corpus import Corpus
from .schemas import EXPORTED

PIPELINE = Path(__file__).resolve().parents[2]
REPO = PIPELINE.parent
WEB_DATA = REPO / "web" / "data"


def export_schemas() -> None:
    out = WEB_DATA / "schemas"
    out.mkdir(parents=True, exist_ok=True)
    for model in EXPORTED:
        path = out / f"{model.__name__}.json"
        path.write_text(json.dumps(model.model_json_schema(), indent=2, ensure_ascii=False) + "\n")
        print(f"wrote {path.relative_to(REPO)}")


def export_corpus(include_fixtures: bool) -> None:
    roots = [PIPELINE / "corpus" / j for j in ("eu", "intl", "cz", "de")]
    if include_fixtures:
        roots.append(PIPELINE / "corpus" / "fixtures")
    corpus = Corpus.load(*[r for r in roots if r.exists()])
    n = corpus.export_snapshot(WEB_DATA / "corpus.json")
    print(f"wrote web/data/corpus.json ({n} provision versions)")


def main() -> None:
    parser = argparse.ArgumentParser(prog="cherenkov")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("export-schemas", help="Pydantic → web/data/schemas/*.json")
    c = sub.add_parser("export-corpus", help="corpus/**.jsonl → web/data/corpus.json")
    c.add_argument("--fixtures", action="store_true", help="include fixture provisions (demo only)")
    args = parser.parse_args()
    if args.cmd == "export-schemas":
        export_schemas()
    elif args.cmd == "export-corpus":
        export_corpus(args.fixtures)


if __name__ == "__main__":
    main()
