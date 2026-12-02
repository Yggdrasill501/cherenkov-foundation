"""Ingest Czech law from e-Sbírka (official electronic Collection of Laws, Ministry of the Interior).

    cd pipeline && uv run python corpus/ingest/cz.py [--refresh]

API: the public, unauthenticated JSON API the e-Sbírka portal itself uses
(https://e-sbirka.gov.cz/sbr-cache/dokumenty-sbirky/<stale-url>/...):
  /historie            every consolidated version (znění) with datumUcinnostiZneniOd / ...Do (inclusive)
  /fragmenty?cisloStranky=N   the text of one version as a flat list of fragments (§, odstavec, písmeno, bod)
Reuse: legal regulations are "úřední dílo" excluded from copyright (§ 3 písm. a) zákona č. 121/2000 Sb.).
See corpus/SOURCES.md.

One record per odstavec ("§ 16 odst. 1"); a § without odstavce is one record ("§ 13"); annex items as
"Příloha č. 1 bod 1 písm. a)". `text` = "<§> <nadpis>" line + verbatim fragment texts, one per line.

Versions (grounded in e-Sbírka's own version history):
- versions = all effective consolidated versions (MINULE, AKTUALNI, BUDOUCI) back to `oldest` per act;
  never-effective versions (MINULE_NEUCINNE) are skipped;
- for every wanted provision, consecutive versions with identical wording are merged into one record:
  valid_from = start of the earliest version in the run, valid_to = start of the next version whose
  wording differs or that no longer contains the provision (exclusive), None if still identical in the
  newest version (incl. an already published future version, typZneni BUDOUCI);
- if a run reaches `oldest` (the oldest version we fetched), its valid_from is a lower bound (printed and
  recorded in SOURCES.md), unless `oldest` is the act's first effective version.
"""

from __future__ import annotations

import html
import json
import re
import sys
import urllib.parse
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import pairwise

from common import CORPUS, RAW, clean_ws, compare_key, fetch, write_jsonl

API = "https://e-sbirka.gov.cz/sbr-cache/dokumenty-sbirky/"
PORTAL = "https://e-sbirka.gov.cz"
JSON_H = {"Accept": "application/json"}
EFFECTIVE = {"MINULE", "AKTUALNI", "BUDOUCI"}

LIFECYCLE = ["siting", "construction", "commissioning", "operation", "decommissioning"]

ACTS = [
    {
        "file": "263_2016",
        "stale": "/sb/2016/263",
        "act_id": "263/2016 Sb.",
        "oldest": "2017-01-01",  # first effective version (účinnost 1. 1. 2017): full history
        "paragraphs": {
            "9": LIFECYCLE,  # Povolení
            "13": LIFECYCLE,  # Předpoklady povolení a registrace
            "16": LIFECYCLE,  # Žádost o povolení
            "19": LIFECYCLE,  # Postup při vydávání povolení
            "21": LIFECYCLE,  # Náležitosti a doba platnosti povolení
            "24": LIFECYCLE,  # Dokumentace pro povolovanou činnost a její změny
            "45": LIFECYCLE,  # Principy bezpečného využívání jaderné energie
            "46": ["siting", "construction"],  # Požadavky na projekt jaderného zařízení
            "47": ["siting"],  # Umístění jaderného zařízení
            "48": LIFECYCLE,  # Hodnocení bezpečnosti
        },
        # Příloha č. 1 bod 1 (documentation per licensed activity for nuclear installations): one record per písmeno
        "annex": {"priloha": "1", "bod": "1"},
    },
    {
        "file": "100_2001",
        "stale": "/sb/2001/100",
        "act_id": "100/2001 Sb.",
        # 39/2015 Sb. (účinnost 1. 4. 2015) rewrote the EIA act; we walk back to the version before it so a
        # change at 2015-04-01 is detected, not assumed.
        "oldest": "2013-01-01",
        "paragraphs": {
            "9f": ["eia"],  # Mezistátní navazující řízení
            "11": ["eia"],  # Předmět posuzování vlivů na ŽP přesahujících hranice ČR
            "12": ["eia"],  # Způsob mezistátního posuzování
            "13": ["eia"],  # Mezistátní posuzování záměru prováděného na území ČR
        },
        "annex": None,
    },
]

TAG = re.compile(r"<[^>]+>")


def frag_text(f: dict) -> str:
    x = f.get("xhtml") or ""
    x = re.sub(r"<br\s*/?>", " ", x)
    return clean_ws(html.unescape(TAG.sub("", x))).replace("\n", " ")


def q(stale: str) -> str:
    return urllib.parse.quote(stale, safe="")


@dataclass
class Unit:
    provision_id: str
    text: str
    url: str


def version_fragments(act: dict, stale: str, need_end: bool) -> list[dict]:
    """All fragments of one version, page by page (cached). Stops early once past the wanted §§ unless the
    annex (at the end of the document) is wanted."""
    wanted = {f"par_{p}" for p in act["paragraphs"]}
    frags: list[dict] = []
    page = 0
    while True:
        body, _ = fetch(
            f"{API}{q(stale)}/fragmenty?cisloStranky={page}",
            RAW / "cz" / act["file"] / f"{stale.rsplit('/', 1)[-1]}_p{page}.json",
            headers=JSON_H,
        )
        d = json.loads(body)
        frags += d["seznam"]
        page += 1
        if page >= d["pocetStranek"]:
            return frags
        if not need_end:
            segs = [set(f["eli"].split("/")) for f in frags]
            seen = {w for w in wanted if any(w in s for s in segs)}
            # a later § than all wanted ones on this page means we are past them
            nums = [int(m.group(1)) for f in d["seznam"] for m in [re.search(r"/par_(\d+)", f["eli"])] if m]
            max_wanted = max(int(re.match(r"\d+", p).group()) for p in act["paragraphs"])
            if seen == wanted and nums and max(nums) > max_wanted:
                return frags


def units_of_version(act: dict, frags: list[dict]) -> dict[str, Unit]:
    out: dict[str, Unit] = {}
    # --- paragraphs
    for par in act["paragraphs"]:
        pat = re.compile(rf"/par_{re.escape(par)}(/|$)")
        fs = [f for f in frags if pat.search(f["eli"])]
        if not fs:
            continue
        head = frag_text(fs[0])  # "§ 16"
        nadpis = frag_text(fs[1]) if len(fs) > 1 and fs[1]["kodTypuFragmentu"].startswith("Nadpis") else ""
        heading = f"{head} {nadpis}".strip()
        body = [f for f in fs[1:] if not f["kodTypuFragmentu"].startswith("Nadpis")]
        odst = [f for f in body if re.search(r"/odst_\d+[a-z]?$", f["eli"])]
        if not odst:
            groups = [(f"§ {par}", fs[0], body)]
        else:
            groups = []
            for o in odst:
                n = re.search(r"/odst_(\d+[a-z]?)$", o["eli"]).group(1)
                members = [f for f in body if f["eli"] == o["eli"] or f["eli"].startswith(o["eli"] + "/")]
                groups.append((f"§ {par} odst. {n}", o, members))
        for pid, first, members in groups:
            lines = [frag_text(f) for f in members]
            lines = [ln for ln in lines if ln]
            joined = " ".join(lines)
            if not lines or re.fullmatch(r"(\(\d+[a-z]?\)\s*)?(Zrušen[oa]?|zrušen[oa]?)\.?", joined):
                continue
            out[pid] = Unit(pid, "\n".join([heading, *lines]), PORTAL + first["staleUrl"])
    # --- annex: Příloha č. X bod Y písm. z)
    ann = act.get("annex")
    if ann:
        root = f"/prilohy/priloha_{ann['priloha']}"
        fs = [f for f in frags if re.search(rf"{root}(/|$)", f["eli"])]
        if fs:
            # "Příloha č. 1" header + the annex heading directly under it
            title = [
                frag_text(f)
                for f in fs
                if f["eli"].endswith(root)
                or (
                    f["kodTypuFragmentu"].startswith("Nadpis")
                    and re.fullmatch(rf".*{root}/frag_\d+", f["eli"])
                )
            ]
            bod_eli = next(f["eli"] for f in fs if f["eli"].endswith(f"{root}/bod_{ann['bod']}"))
            bod = next(f for f in fs if f["eli"] == bod_eli)
            letters = [f for f in fs if re.fullmatch(rf".*{root}/bod_{ann['bod']}/pism_[a-z]+", f["eli"])]
            for let in letters:
                ch = let["eli"].rsplit("_", 1)[-1]
                members = [f for f in fs if f["eli"] == let["eli"] or f["eli"].startswith(let["eli"] + "/")]
                pid = f"Příloha č. {ann['priloha']} bod {ann['bod']} písm. {ch})"
                lines = [*title, frag_text(bod), *[frag_text(f) for f in members]]
                out[pid] = Unit(pid, "\n".join(ln for ln in lines if ln), PORTAL + let["staleUrl"])
    return out


def annex_phases(text: str) -> list[str]:
    first = text.split("\n")[3].lower() if text.count("\n") >= 3 else text.lower()
    for key, ph in (
        ("umístění", "siting"),
        ("výstavb", "construction"),
        ("uvádění do provozu", "commissioning"),
        ("spouštění", "commissioning"),
        ("vyřazování", "decommissioning"),
        ("provoz", "operation"),
    ):
        if key in first:
            return [ph]
    return LIFECYCLE


def ingest(act: dict) -> list[dict]:
    hist_body, _ = fetch(
        f"{API}{q(act['stale'] + '/0000-00-00')}/historie",
        RAW / "cz" / act["file"] / "historie.json",
        headers=JSON_H,
    )
    hist = json.loads(hist_body)["historie"]
    versions = sorted(
        (v for v in hist if v["typZneni"] in EFFECTIVE and v["datumUcinnostiZneniOd"] >= act["oldest"]),
        key=lambda v: v["datumUcinnostiZneniOd"],
    )
    first_effective = min(v["datumUcinnostiZneniOd"] for v in hist if v["typZneni"] in EFFECTIVE)
    # consistency: each version ends the day before the next one starts
    for a, b in pairwise(versions):
        end = date.fromisoformat(a["datumUcinnostiZneniDo"])
        assert end + timedelta(days=1) == date.fromisoformat(b["datumUcinnostiZneniOd"]), (a, b)
    meta_body, _ = fetch(
        f"{API}{q(act['stale'] + '/0000-00-00')}", RAW / "cz" / act["file"] / "dokument.json", headers=JSON_H
    )
    meta = json.loads(meta_body)
    act_title = meta["uplnaCitace"].split("Sb., ", 1)[-1]
    print(
        f"{act['act_id']} ({act_title}): {len(versions)} versions {versions[0]['datumUcinnostiZneniOd']} .. "
        f"{versions[-1]['datumUcinnostiZneniOd']} ({versions[-1]['typZneni']})"
    )

    per_version: list[tuple[dict, dict[str, Unit], str]] = []
    for v in versions:
        frags = version_fragments(act, v["staleUrl"], need_end=bool(act.get("annex")))
        meta_file = RAW / "cz" / act["file"] / f"{v['staleUrl'].rsplit('/', 1)[-1]}_p0.json.meta.json"
        retrieved_at = json.loads(meta_file.read_text())["retrieved_at"]
        per_version.append((v, units_of_version(act, frags), retrieved_at))

    all_ids = sorted({pid for _, units, _ in per_version for pid in units}, key=_sort_key)
    records = []
    lower_bound_notes = []
    for pid in all_ids:
        run_start = None  # index into per_version where the current wording run started
        for i, (v, units, _) in enumerate(per_version + [(None, {}, None)]):
            cur = units.get(pid)
            prev = per_version[i - 1][1].get(pid) if i > 0 else None
            same = cur is not None and prev is not None and compare_key(cur.text) == compare_key(prev.text)
            if run_start is not None and not same:  # close the run that ended at i-1
                start_v = per_version[run_start][0]
                # cite the version in force today if it is part of the run, else the newest one before today
                today = date.today().isoformat()
                run = per_version[run_start:i]
                cite = [x for x in run if x[0]["datumUcinnostiZneniOd"] <= today] or run[:1]
                _, runits, rat = cite[-1]
                unit = runits[pid]
                valid_to = v["datumUcinnostiZneniOd"] if v is not None else None
                records.append(_record(act, act_title, unit, start_v["datumUcinnostiZneniOd"], valid_to, rat))
                if run_start == 0 and act["oldest"] > first_effective:
                    lower_bound_notes.append(pid)
                run_start = None
            if cur is not None and run_start is None:
                run_start = i
    if lower_bound_notes:
        print(
            f"  valid_from is a lower bound (wording unchanged back to {act['oldest']}): {lower_bound_notes}"
        )
    multi = sorted(
        {
            r["provision_id"]
            for r in records
            if sum(x["provision_id"] == r["provision_id"] for x in records) > 1
        },
        key=_sort_key,
    )
    print(f"  {len(all_ids)} provisions, {len(records)} versions; with >1 version: {multi}")
    return records


def _sort_key(pid: str):
    return (pid.startswith("Příloha"), [int(n) if n.isdigit() else 0 for n in re.findall(r"\d+", pid)], pid)


def _record(act, act_title, unit: Unit, valid_from: str, valid_to: str | None, retrieved_at: str) -> dict:
    if unit.provision_id.startswith("Příloha"):
        phases = annex_phases(unit.text)
    else:
        par = re.match(r"§ (\d+[a-z]?)", unit.provision_id).group(1)
        phases = act["paragraphs"][par]
    return {
        "jurisdiction": "CZ",
        "source": "e-Sbírka",
        "act_id": act["act_id"],
        "act_title": act_title,
        "provision_id": unit.provision_id,
        "text": unit.text,
        "language": "cs",
        "valid_from": valid_from,
        "valid_to": valid_to,
        "url": unit.url,
        "retrieved_at": retrieved_at,
        "binding": "law",
        "phases": phases,
    }


def main() -> None:
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for act in ACTS:
        if only and act["file"] not in only:
            continue
        write_jsonl(ingest(act), CORPUS / "cz" / f"{act['file']}.jsonl")


if __name__ == "__main__":
    main()
