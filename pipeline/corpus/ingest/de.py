"""Ingest German federal law from gesetze-im-internet.de (BMJ / Bundesamt für Justiz), XML download per law.

    cd pipeline && uv run python corpus/ingest/de.py [--refresh]

Source: https://www.gesetze-im-internet.de/<law>/xml.zip  (DTD: https://www.gesetze-im-internet.de/dtd/1.01/gii-norm.dtd)
Reuse: laws are official works without copyright (§ 5 Abs. 1 UrhG); the portal offers the XML expressly for
automated processing (https://www.gesetze-im-internet.de/hinweise.html, section 6). See corpus/SOURCES.md.

One record per Absatz ("§ 7 Abs. 1"); a § without numbered Absätze is one record ("§ 1").
`text` = "<§> <Überschrift>" line + the verbatim Absatz text (lists rendered one item per line).

Versions: gesetze-im-internet.de only serves the current consolidated text, with no per-§ history.
valid_from = the XML `builddate` (the day BfJ generated this consolidated text). Per the portal's notes
(section 3) amendments are only worked into the text once they are in force, so the wording is attested as
in force on that day. It is a lower bound: the wording may be older, we just cannot prove it from this source.
valid_to = None (current). Re-ingesting later must close these records (valid_to) before adding new ones.
"""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import date

from common import CORPUS, RAW, clean_ws, fetch, write_jsonl

BASE = "https://www.gesetze-im-internet.de"

# law slug on the portal -> (act_id, wanted §§ with phases)
LAWS: dict[str, tuple[str, dict[str, list[str]]]] = {
    "atg": (
        "AtG",
        {
            "§ 1": [],
            "§ 7": ["siting", "construction", "commissioning", "operation", "decommissioning"],
            "§ 7a": ["siting", "construction"],
            "§ 7b": ["construction", "operation", "decommissioning"],
            "§ 7c": ["construction", "commissioning", "operation", "decommissioning"],
            "§ 7d": ["operation"],
            "§ 9a": ["operation", "decommissioning"],
            "§ 19a": ["operation"],
            "§ 24": [],
        },
    ),
    "uvpg": (
        "UVPG",
        {f"§ {n}": ["eia"] for n in range(54, 65)},  # Teil 5: Grenzüberschreitende Umweltprüfungen
    ),
}

ABS_RE = re.compile(r"^\((\d+[a-z]?)\)\s")


def render(el: ET.Element) -> str:
    """Flatten a GII <P>/<DD>/... element to text; DL items become their own lines ("1. ...")."""
    out: list[str] = [el.text or ""]
    for child in el:
        tag = child.tag
        if tag in ("FnR", "Footnotes", "Footnote", "FnArea", "kommentar"):
            pass  # editorial footnote markers, not part of the norm text
        elif tag == "BR":
            out.append("\n")
        elif tag == "DL":
            items: list[str] = []
            label = ""
            for item in child:
                if item.tag == "DT":
                    label = render(item).strip()
                elif item.tag == "DD":
                    body = render(item).strip()
                    items.append(f"{label} {body}".strip())
                    label = ""
            out.append("\n" + "\n".join(items) + "\n")
        elif tag == "table":
            rows = []
            for row in child.iter("row"):
                rows.append(" | ".join(render(e).strip() for e in row.findall("entry")))
            out.append("\n" + "\n".join(rows) + "\n")
        else:
            out.append(render(child))
        out.append(child.tail or "")
    return "".join(out)


def norm_text_paragraphs(norm: ET.Element) -> list[str]:
    content = norm.find("textdaten/text/Content")
    if content is None:
        return []
    paras = [clean_ws(render(p)) for p in content.findall("P")]
    return [p for p in paras if p]


def ingest(slug: str, act_id: str, wanted: dict[str, list[str]]) -> list[dict]:
    body, retrieved_at = fetch(f"{BASE}/{slug}/xml.zip", RAW / "de" / f"{slug}.xml.zip")
    with zipfile.ZipFile(io.BytesIO(body)) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".xml"))
        xml_bytes = zf.read(name)
    root = ET.fromstring(xml_bytes)
    build = root.get("builddate")  # e.g. 20260818215511
    valid_from = date(int(build[:4]), int(build[4:6]), int(build[6:8]))

    head = root.find("norm/metadaten")
    act_title = f"{head.findtext('langue').strip()} ({head.findtext('kurzue') or act_id})".strip()
    stand = [s.findtext("standkommentar") for s in head.findall("standangabe")]
    print(f"{act_id}: builddate {build}; Stand: {stand}")

    records = []
    found = set()
    for norm in root.findall("norm"):
        meta = norm.find("metadaten")
        enbez = (meta.findtext("enbez") or "").strip()
        if enbez not in wanted:
            continue
        found.add(enbez)
        titel = clean_ws(meta.findtext("titel") or "")
        heading = f"{enbez} {titel}".strip()
        paras = norm_text_paragraphs(norm)
        if not paras or all(p in ("-", "(weggefallen)") for p in paras):
            print(f"  skip {enbez}: no text")
            continue
        url = f"{BASE}/{slug}/__{enbez.replace('§', '').strip()}.html"

        # group <P> into Absätze: a P starting with "(n)" opens a new Absatz; others continue the previous one
        groups: list[tuple[str | None, list[str]]] = []
        for p in paras:
            m = ABS_RE.match(p)
            if m or not groups:
                groups.append((m.group(1) if m else None, [p]))
            else:
                groups[-1][1].append(p)
        numbered = [g for g in groups if g[0] is not None]
        if len(numbered) <= 1:  # no Absatz structure: one record for the whole §
            units = [(enbez, paras)]
        else:
            units = [(f"{enbez} Abs. {n}" if n else enbez, ps) for n, ps in groups]
        for provision_id, ps in units:
            text = "\n".join([heading, *ps])
            if re.fullmatch(r"\(\d+[a-z]?\)\s*\(weggefallen\)", "\n".join(ps)):
                continue
            records.append(
                {
                    "jurisdiction": "DE",
                    "source": "gesetze-im-internet.de",
                    "act_id": act_id,
                    "act_title": act_title,
                    "provision_id": provision_id,
                    "text": text,
                    "language": "de",
                    "valid_from": valid_from.isoformat(),
                    "valid_to": None,
                    "url": url,
                    "retrieved_at": retrieved_at,
                    "binding": "law",
                    "phases": wanted[enbez],
                }
            )
    missing = set(wanted) - found
    if missing:
        raise SystemExit(f"{act_id}: not found in XML: {sorted(missing)}")
    return records


def main() -> None:
    for slug, (act_id, wanted) in LAWS.items():
        write_jsonl(ingest(slug, act_id, wanted), CORPUS / "de" / f"{slug}.jsonl")


if __name__ == "__main__":
    main()
