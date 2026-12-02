"""Proves that `as_of` picks the version of a provision that was in force on that date.

Part 1 runs on REAL law from the ingested corpus (corpus/eu, corpus/cz): provisions with two official
versions whose validity dates come from the portals themselves (CELLAR entry-into-force dates; e-Sbírka
version history). Part 2 keeps the original fixture proof (the unit tests use the same fixtures).
    uv run python scripts/prove_as_of.py
"""

from datetime import date, timedelta
from itertools import pairwise
from pathlib import Path

from cherenkov.corpus import Corpus
from cherenkov.schemas import Jurisdiction, Provision

CORPUS = Path(__file__).resolve().parents[1] / "corpus"


def versions(corpus: Corpus, key: str) -> list[Provision]:
    return sorted((p for p in corpus.provisions if p.key == key), key=lambda p: p.valid_from)


def prove_real(corpus: Corpus, key: str, query: str, jurisdiction: Jurisdiction) -> None:
    vs = versions(corpus, key)
    assert len(vs) >= 2, f"{key}: expected at least two versions in the corpus, found {len(vs)}"
    print(f"== {key}: {len(vs)} versions")
    for v in vs:
        print(f"   [{v.valid_from} .. {v.valid_to or 'open'})  {v.url}")
    for old, new in pairwise(vs):
        switch = new.valid_from
        assert old.valid_to == switch, f"{key}: gap/overlap between versions at {switch}"
        for as_of, expected in ((switch - timedelta(days=1), old), (switch, new)):
            hits = corpus.search(query, jurisdiction, as_of, k=50)
            picked = [h.provision for h in hits if h.provision.key == key]
            assert len(picked) == 1, f"{key} as_of {as_of}: expected exactly one version, got {len(picked)}"
            assert picked[0] is expected, f"{key} as_of {as_of}: wrong version"
            first_line_diff = next(
                (ln for ln in expected.text.splitlines() if ln not in (old if expected is new else new).text),
                expected.text.splitlines()[-1],
            )
            print(f"   as_of {as_of} -> {picked[0].citation()}")
            print(f"      differs: {first_line_diff[:160]}")
    print()


real = Corpus.load(*(CORPUS / j for j in ("eu", "cz", "de") if (CORPUS / j).exists()))

# EU: EIA Directive Art. 7 (transboundary), amended by Directive 2014/52/EU (in force 2014-05-15)
prove_real(
    real,
    "EU:2011/92/EU:Art. 7",
    "grenzüberschreitende Auswirkungen Konsultationen Mitgliedstaat",
    Jurisdiction.EU,
)
# CZ: a licensing provision of the Atomic Act with more than one version in e-Sbírka's history
CZ_KEY = "CZ:263/2016 Sb.:§ 16 odst. 1"
prove_real(real, CZ_KEY, "žádost o povolení musí obsahovat předmět povolované činnosti", Jurisdiction.CZ)

# ---------------------------------------------------------------- fixtures (unchanged proof)
fixtures = Corpus.load(CORPUS / "fixtures")
for as_of in (date(2024, 3, 1), date(2025, 6, 30), date(2025, 7, 1), date(2026, 12, 2)):
    h = fixtures.search("siting licence site report", Jurisdiction.CZ, as_of, k=1)[0]
    print(f"[fixture] as_of {as_of}  →  {h.citation}\n    {h.provision.text}\n")
assert "v1" in fixtures.search("siting licence", Jurisdiction.CZ, date(2025, 6, 30), k=1)[0].provision.text
assert "v2" in fixtures.search("siting licence", Jurisdiction.CZ, date(2025, 7, 1), k=1)[0].provision.text
print(
    "OK: as_of selects the version in force on the date (valid_to is exclusive), on real law and on fixtures."
)
