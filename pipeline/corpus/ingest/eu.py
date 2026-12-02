"""Ingest EU directives (EUR-Lex content) from the Publications Office CELLAR repository.

    cd pipeline && uv run python corpus/ingest/eu.py [--refresh]

Why CELLAR and not eur-lex.europa.eu: EUR-Lex answers automated clients with a bot challenge (HTTP 202, empty
body). CELLAR (http://publications.europa.eu/resource/celex/<CELEX>) is the Publications Office repository that
EUR-Lex itself is built on; it serves the same documents by content negotiation (Accept-Language). Records cite
the human-facing EUR-Lex URL of the same CELEX number.

Reuse: © European Union; reuse authorised provided the source is acknowledged (Commission Decision
2011/833/EU, Art. 6). Only the Official Journal text is authentic; consolidated versions are documentation
produced by the Publications Office. See corpus/SOURCES.md.

One record per Article ("Art. 7"). `text` = "Artikel N" + article heading + verbatim article text.

Versions (grounded, not guessed):
- the CELLAR SPARQL endpoint lists every consolidated version (CELEX 0yyyyLnnnn-YYYYMMDD) with its date of
  entry into force, plus the entry-into-force date of the original act; the script asserts the expected list
  is still complete and the act is still in force;
- an Article is "amended" iff the consolidated text marks it with an amendment marker (▼M1 …) of the amending
  act (consolidation markers are the Publications Office's own record of what changed). The plain-text
  comparison is printed as a cross-check;
- unchanged Article: one record, valid_from = entry into force of the original act, valid_to = None;
- amended Article: original OJ text valid [original EIF, consolidation date), consolidated text valid
  [consolidation date, None); inserted Article: consolidated text only, valid from the consolidation date.

Language: German (the DE adapter is first). The corpus key (jurisdiction:act_id:provision_id) has no language
component, so only one language version of an EU act can be in the corpus at a time (see SOURCES.md).
"""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser

from common import CORPUS, RAW, clean_ws, fetch, write_jsonl

LANG = "de"
CELLAR_LANG = {"de": "deu", "en": "eng", "cs": "ces"}[LANG]
EURLEX_LANG = LANG.upper()
SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"

ALL_LIFECYCLE = ["siting", "construction", "commissioning", "operation", "decommissioning"]

ACTS = [
    {
        "act_id": "2009/71/Euratom",
        "file": "2009_71_euratom",
        "act_title": "Richtlinie 2009/71/Euratom des Rates vom 25. Juni 2009 über einen Gemeinschaftsrahmen "
        "für die nukleare Sicherheit kerntechnischer Anlagen",
        "title_check": "nukleare Sicherheit kerntechnischer Anlagen",
        "original": "32009L0071",
        "amending": "32014L0087",
        "consolidated": ["02009L0071-20140814"],
        # Articles 1-9 incl. 8a-8e; Arts 10-12 (transposition, entry into force, addressees) left out
        "articles": {
            "1": [],
            "2": [],
            "3": ALL_LIFECYCLE,
            "4": ALL_LIFECYCLE,
            "5": ALL_LIFECYCLE,
            "6": ALL_LIFECYCLE,
            "7": ALL_LIFECYCLE,
            "8": ALL_LIFECYCLE,
            "8a": ALL_LIFECYCLE,
            "8b": ALL_LIFECYCLE,
            "8c": ALL_LIFECYCLE,
            "8d": ["operation"],
            "8e": ALL_LIFECYCLE,
            "9": [],
        },
    },
    {
        "act_id": "2011/92/EU",
        "file": "2011_92_eu",
        "act_title": "Richtlinie 2011/92/EU des Europäischen Parlaments und des Rates vom 13. Dezember 2011 "
        "über die Umweltverträglichkeitsprüfung bei bestimmten öffentlichen und privaten Projekten",
        "title_check": "Umweltverträglichkeitsprüfung bei bestimmten öffentlichen und privaten Projekten",
        "original": "32011L0092",
        "amending": "32014L0052",
        "consolidated": ["02011L0092-20140515"],
        "articles": {a: ["eia"] for a in ("1", "2", "4", "5", "6", "7", "8", "8a", "9")},
    },
]

ARTICLE_P = {"oj-ti-art", "title-article-norm"}
SUBTITLE_P = {"oj-sti-art", "stitle-article-norm"}
TEXT_P = {"oj-normal", "norm", "list"}
SKIP_P = {"modref", "oj-note", "footnote", "arrow", "reference"}
STOP_P_PREFIX = (
    "oj-ti-section",
    "title-division",
    "oj-final",
    "oj-signatory",
    "signatory",
    "final",
    "title-annex",
    "oj-ti-annex",
    "oj-doc-ti",
    "title-doc",
    "hd-",
)


@dataclass
class Article:
    number: str
    heading: str = ""
    lines: list[str] = field(default_factory=list)
    amended_by: set[str] = field(default_factory=set)  # CELEX numbers from ▼M markers inside the article


class DirectiveParser(HTMLParser):
    """Collects Articles from CELLAR XHTML (both OJ 'oj-*' and consolidated 'norm' layouts).

    Inside an Article every text node is kept (also text sitting directly in table cells), a line break is
    inserted after each paragraph/row, and the first cell of a table row (the list label "a)", "1.") is joined
    to the row's text. Amendment markers (▼B, ▼M1 …), footnote markers and footnotes are dropped.
    Each Article also records which source act the consolidation markers attribute its content to.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.articles: dict[str, Article] = {}
        self.current: Article | None = None
        self.mode: str | None = None  # 'title' | 'subtitle' while reading those paragraphs
        self.buf: list[str] = []  # title/subtitle text
        self.body: list[str] = []  # article body text of the current article
        self.skip_depth = 0  # >0 while inside an element we ignore
        self.modref_depth = 0  # >0 while inside a ▼ marker paragraph
        self.active_source: str | None = None  # CELEX of the last ▼ marker seen
        self.rows: list[int] = []  # stack of current cell index per open <tr>
        self.unknown_classes: set[str] = set()

    def _finish_article(self) -> None:
        if self.current is not None:
            text = clean_ws("".join(self.body))
            text = re.sub(r"[ \t]*\(\s*\)", "", text)  # empty brackets left by removed footnote markers
            self.current.lines = [ln for ln in text.split("\n") if ln.strip()]
        self.current, self.body = None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = set((a.get("class") or "").split())
        if self.skip_depth:
            self.skip_depth += 1
            if self.modref_depth:
                self.modref_depth += 1
                href = a.get("href") or ""
                if tag == "a" and href.startswith("http://publications.europa.eu/resource/celex/"):
                    self.active_source = href.rsplit("/", 1)[-1]
            return
        if tag == "p":
            if classes & SKIP_P:
                self.skip_depth = 1
                if "modref" in classes:
                    self.modref_depth = 1
                return
            if classes & ARTICLE_P:
                self._finish_article()
                self.mode, self.buf = "title", []
                return
            if classes & SUBTITLE_P:
                self.mode, self.buf = "subtitle", []
                return
            if any(c.startswith(STOP_P_PREFIX) for c in classes):
                self._finish_article()
                return
            if classes - TEXT_P - {"dlist-term", "dlist-definition"}:
                self.unknown_classes |= classes
            if self.current is not None and self.active_source:
                self.current.amended_by.add(self.active_source)
            return
        if tag == "a" and (a.get("href") or "").startswith("#"):
            self.skip_depth = 1  # footnote reference marker
            return
        if tag == "span" and "oj-note-tag" in classes:
            self.skip_depth = 1
            return
        if tag == "tr":
            self.rows.append(0)
        elif tag == "td" and self.rows:
            self.rows[-1] += 1
        elif tag == "br" and (self.mode or self.current is not None):
            (self.buf if self.mode else self.body).append(" ")

    def handle_startendtag(self, tag, attrs):
        if tag == "br" and not self.skip_depth and (self.mode or self.current is not None):
            (self.buf if self.mode else self.body).append(" ")

    def handle_endtag(self, tag):
        if self.skip_depth:
            self.skip_depth -= 1
            if self.modref_depth:
                self.modref_depth -= 1
            return
        if tag == "p" and self.mode:
            text = clean_ws("".join(self.buf)).replace("\n", " ")
            self.buf = []
            if self.mode == "title":
                m = re.match(r"^Art(?:ikel|icle|\.)\s*(\d+[a-z]?)$", text)
                if m:
                    self.current = Article(number=m.group(1))
                    self.articles[self.current.number] = self.current
                    if self.active_source:
                        self.current.amended_by.add(self.active_source)
            elif self.current is not None:
                self.current.heading = (self.current.heading + " " + text).strip()
            self.mode = None
            return
        if self.current is None:
            if tag == "tr" and self.rows:
                self.rows.pop()
            return
        if tag == "p":
            in_label_cell = bool(self.rows) and self.rows[-1] == 1
            self.body.append(" " if in_label_cell else "\n")
        elif tag == "td":
            self.body.append(" ")
        elif tag == "tr":
            if self.rows:
                self.rows.pop()
            self.body.append("\n")
        elif tag in ("div", "table"):
            self.body.append("\n")

    def handle_data(self, data):
        if self.skip_depth:
            return
        data = re.sub(r"[ \t\r\n]+", " ", data)  # source-formatting newlines are not line breaks
        if self.mode:
            self.buf.append(data)
        elif self.current is not None:
            self.body.append(data)

    def close(self) -> None:
        super().close()
        self._finish_article()


def cellar(celex: str) -> tuple[str, str]:
    body, retrieved_at = fetch(
        f"http://publications.europa.eu/resource/celex/{celex}",
        RAW / "eu" / f"{celex}.{LANG}.xhtml",
        headers={"Accept": "application/xhtml+xml, text/html;q=0.9", "Accept-Language": CELLAR_LANG},
    )
    return body.decode("utf-8"), retrieved_at


def sparql_versions(act: dict) -> dict[str, dict]:
    """celex -> {eif, in_force} for the original act and all its consolidated versions."""
    base = act["original"][1:]  # e.g. 2009L0071
    q = f"""
PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
SELECT DISTINCT ?celex ?eif ?inforce WHERE {{
  ?w cdm:resource_legal_id_celex ?celex .
  FILTER(STR(?celex) = "{act["original"]}" || STRSTARTS(STR(?celex), "0{base}"))
  OPTIONAL {{ ?w cdm:resource_legal_date_entry-into-force ?eif }}
  OPTIONAL {{ ?w cdm:resource_legal_in-force ?inforce }}
}} ORDER BY ?celex"""
    url = SPARQL + "?" + urllib.parse.urlencode({"query": q})
    body, _ = fetch(
        url, RAW / "eu" / f"sparql_{base}.json", headers={"Accept": "application/sparql-results+json"}
    )
    out: dict[str, dict] = {}
    for b in json.loads(body)["results"]["bindings"]:
        c = b["celex"]["value"]
        rec = out.setdefault(c, {"eif": set(), "in_force": set()})
        if "eif" in b:
            rec["eif"].add(b["eif"]["value"])
        if "inforce" in b:
            rec["in_force"].add(b["inforce"]["value"])
    return out


def article_text(art: Article) -> str:
    head = f"Artikel {art.number}"
    lines = [head] + ([art.heading] if art.heading else []) + art.lines
    return "\n".join(lines)


def loose(text: str) -> str:
    return re.sub(r"[^0-9a-zäöüß]+", "", text.lower())


def eurlex_url(celex: str) -> str:
    return f"https://eur-lex.europa.eu/legal-content/{EURLEX_LANG}/TXT/?uri=CELEX:{celex}"


def ingest(act: dict) -> list[dict]:
    versions = sparql_versions(act)
    cons_found = sorted(c for c in versions if c.startswith("0"))
    if cons_found != act["consolidated"]:
        sys.exit(
            f"{act['act_id']}: consolidated versions on CELLAR {cons_found} != expected {act['consolidated']}"
            " -> update ACTS (a new consolidation exists) before ingesting"
        )
    orig_eif = date.fromisoformat(min(versions[act["original"]]["eif"]))
    in_force = versions[act["original"]]["in_force"]
    print(f"{act['act_id']}: original EIF {orig_eif}, in force flag {in_force}, consolidated {cons_found}")
    if in_force and "true" not in in_force and "1" not in in_force:
        sys.exit(f"{act['act_id']}: CELLAR says not in force: {in_force}")
    assert len(act["consolidated"]) == 1, "multi-step consolidation chains not implemented"
    cons = act["consolidated"][0]
    cons_date = date.fromisoformat(min(versions[cons]["eif"]))
    assert cons_date.strftime("%Y%m%d") == cons.split("-")[1], (cons, cons_date)

    orig_html, orig_at = cellar(act["original"])
    cons_html, cons_at = cellar(cons)
    if act["title_check"] not in orig_html:
        sys.exit(f"{act['act_id']}: title check failed on {act['original']}")
    po, pc = DirectiveParser(), DirectiveParser()
    po.feed(orig_html)
    po.close()
    pc.feed(cons_html)
    pc.close()

    records = []
    for num, phases in act["articles"].items():
        o, c = po.articles.get(num), pc.articles.get(num)
        if c is None:
            sys.exit(f"{act['act_id']}: Art. {num} not found in consolidated text")
        marked = act["amending"] in c.amended_by
        same_text = o is not None and loose(article_text(o)) == loose(article_text(c))
        if o is not None and marked == same_text:
            print(
                f"  note Art. {num}: amendment marker={marked} but text identical={same_text} (marker wins)"
            )
        base = {
            "jurisdiction": "EU",
            "source": "EUR-Lex",
            "act_id": act["act_id"],
            "act_title": act["act_title"],
            "provision_id": f"Art. {num}",
            "language": LANG,
            "binding": "law",
            "phases": phases,
        }
        if o is None:  # inserted by the amending act
            records.append(
                {
                    **base,
                    "text": article_text(c),
                    "valid_from": cons_date.isoformat(),
                    "valid_to": None,
                    "url": eurlex_url(cons),
                    "retrieved_at": cons_at,
                }
            )
            print(f"  Art. {num}: inserted, valid from {cons_date}")
        elif marked:
            records.append(
                {
                    **base,
                    "text": article_text(o),
                    "valid_from": orig_eif.isoformat(),
                    "valid_to": cons_date.isoformat(),
                    "url": eurlex_url(act["original"]),
                    "retrieved_at": orig_at,
                }
            )
            records.append(
                {
                    **base,
                    "text": article_text(c),
                    "valid_from": cons_date.isoformat(),
                    "valid_to": None,
                    "url": eurlex_url(cons),
                    "retrieved_at": cons_at,
                }
            )
            print(f"  Art. {num}: amended, two versions ({orig_eif} -> {cons_date} -> )")
        else:
            records.append(
                {
                    **base,
                    "text": article_text(c),
                    "valid_from": orig_eif.isoformat(),
                    "valid_to": None,
                    "url": eurlex_url(cons),
                    "retrieved_at": cons_at,
                }
            )
            print(f"  Art. {num}: unchanged since {orig_eif}")
    if po.unknown_classes or pc.unknown_classes:
        print(f"  (ignored paragraph classes: {sorted(po.unknown_classes | pc.unknown_classes)})")
    return records


def main() -> None:
    for act in ACTS:
        write_jsonl(ingest(act), CORPUS / "eu" / f"{act['file']}.jsonl")


if __name__ == "__main__":
    main()
