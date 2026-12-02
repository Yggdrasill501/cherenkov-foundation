# Corpus sources

**Every row must be verified (URL opened, reuse terms read) before anything is ingested.** Status column tracks that.
Verified 2026-12-02. Status: `verified` (terms read, reuse permitted, ingested) · `cite-only` (may be cited and
linked, but no text goes into the corpus) · `blocked` (site refuses automated access; terms not read; nothing ingested).

| Jurisdiction | Source | What we need from it | URL | Reuse terms (terms page) | Status |
|---|---|---|---|---|---|
| EU | EUR-Lex (fetched from the Publications Office CELLAR repository) | Euratom nuclear safety directive 2009/71 as amended by 2014/87; EIA directive 2011/92 as amended by 2014/52 | https://eur-lex.europa.eu (records cite EUR-Lex URLs); text fetched from http://publications.europa.eu/resource/celex/{CELEX} | © European Union. Commission Decision 2011/833/EU on the reuse of Commission documents, Art. 6: documents available for reuse without application; conditions may include acknowledging the source (read via CELLAR: http://publications.europa.eu/resource/celex/32011D0833). Publications Office copyright notice: reuse allowed with source acknowledged, refers EUR-Lex content to EUR-Lex's own notice (https://op.europa.eu/en/web/about-us/legal-notices/publications-office-of-the-european-union-copyright). EUR-Lex's own legal notice (https://eur-lex.europa.eu/content/legal-notice/legal-notice.html) **could not be opened**: EUR-Lex answers automated clients with a bot challenge (HTTP 202, empty body), and no browser was available. A human should read it once in a browser. Only the OJ text is authentic; consolidated versions are documentation. | verified (caveat: EUR-Lex notice page itself not read) |
| INTL | UNECE | Espoo Convention (transboundary EIA) | https://unece.org/environmental-policy-1/environmental-assessment | unece.org returns HTTP 403 to automated clients (legal notice / terms pages included). Terms not read. Not in the current ingest scope. | blocked |
| INTL | IAEA | Safety standards (e.g. SSR-1 siting, SSR-2/1 design, GSR Part 4 safety assessment) | https://www.iaea.org/resources/safety-standards | iaea.org returns 402/403 to automated clients. IAEA publication copyright notice (as quoted by search results for https://www.iaea.org/publications/rights-and-permissions and printed in the standards): reuse of whole or parts of texts in printed or electronic form needs permission, usually under royalty agreements. **No IAEA text in the corpus.** Cite by number and paragraph only. | cite-only |
| INTL | WENRA | Reference levels for existing reactors; safety objectives for new reactors | https://www.wenra.eu | https://www.wenra.eu/legal-information: "Copyright © WENRA / All rights reserved". No reuse licence. | cite-only |
| CZ | e-Sbírka (Ministry of the Interior) | Atomic Act 263/2016 Sb.; EIA act 100/2001 Sb.; later: SÚJB implementing decrees | https://e-sbirka.gov.cz (www.e-sbirka.cz redirects there); API https://e-sbirka.gov.cz/sbr-cache/dokumenty-sbirky/… | Legal regulations are "úřední dílo" excluded from copyright: § 3 písm. a) zákona č. 121/2000 Sb. (autorský zákon), read from e-Sbírka itself (version in force from 2025-07-01, https://e-sbirka.gov.cz/sb/2000/121/2025-07-01#par_3). The portal publishes the same data as open data (https://opendata.eselpoint.gov.cz/). No separate portal terms page was found (none in the portal's route list). We extract a small, insubstantial part of the database (database sui generis right not engaged). | verified |
| CZ | SÚJB | Regulator safety guides | https://sujb.gov.cz | No copyright/reuse statement found on the site. Safety guides are not legal regulations, so § 3 písm. a) of 121/2000 Sb. does not clearly cover them. Ask SÚJB or treat as cite-only. | cite-only (until confirmed) |
| DE | gesetze-im-internet.de (BMJ / Bundesamt für Justiz) | AtG, UVPG (transboundary provisions); StrlSchG later if needed | https://www.gesetze-im-internet.de/{law}/xml.zip | Laws are official works without copyright: § 5 Abs. 1 UrhG (read at https://www.gesetze-im-internet.de/urhg/__5.html). Portal notes (https://www.gesetze-im-internet.de/hinweise.html, sections 6–7): XML is offered expressly for automated processing; deep links are expressly allowed. Section 2: the consolidated texts are **not official texts**. The authentic text is the Bundesgesetzblatt. | verified |
| DE | KTA-Geschäftsstelle | KTA safety standards (engineering rules) | https://www.kta-gs.de | https://www.kta-gs.de/impressum-kta: content is subject to German copyright; "Downloads und Kopien dieser Seite sind nur für den privaten, nicht kommerziellen Gebrauch gestattet". KTA rules are private technical standards, which § 5 Abs. 3 UrhG keeps protected even when laws refer to them. | cite-only |
| DE | BASE | Safety requirements for nuclear power plants, decommissioning guidance | https://www.base.bund.de | https://www.base.bund.de/de/service-funktionen/impressum/impressum_inhalt.html: copyright with BASE; storing or processing content in databases needs BASE's prior written consent. (The BMUV "Sicherheitsanforderungen an Kernkraftwerke" published in the Bundesanzeiger may count as official notices under § 5 UrhG; check separately if needed.) | cite-only |

## What is ingested (2026-12-02)

Ingest scripts: `pipeline/corpus/ingest/{de,eu,cz}.py`, stdlib only, sharing `common.py`. They validate every record
against `cherenkov.schemas.Provision`. Raw downloads are cached in `pipeline/corpus/raw/` (git-ignored) with a
`*.meta.json` sidecar (url, final_url, retrieved_at). Re-running a script re-parses the cache; `--refresh` downloads again.
Requests are sequential with a 1.5 s pause.

Text = verbatim official text in the original language. Only whitespace is normalised. List items go on their own
lines, editorial footnote markers are dropped, and the provision's heading line is put first ("§ 7 Genehmigung von Anlagen",
"Artikel 7", "§ 16 Žádost o povolení").

| File | Act | Provisions | Records (versions) |
|---|---|---|---|
| `de/atg.jsonl` | AtG: §§ 1, 7, 7a, 7b, 7c, 7d, 9a, 19a, 24 (per Absatz) | 35 | 35 |
| `de/uvpg.jsonl` | UVPG Teil 5 (grenzüberschreitende Umweltprüfungen): §§ 54–64 (per Absatz) | 39 | 39 |
| `eu/2009_71_euratom.jsonl` | Directive 2009/71/Euratom: Art. 1–9 incl. 8a–8e (German) | 14 | 22 |
| `eu/2011_92_eu.jsonl` | Directive 2011/92/EU: Art. 1, 2, 4, 5, 6, 7, 8, 8a, 9 (German) | 9 | 17 |
| `cz/263_2016.jsonl` | 263/2016 Sb. atomový zákon: §§ 9, 13, 16, 19, 21, 24, 45, 46, 47, 48 (per odstavec) + příloha č. 1 bod 1 písm. a)–h) | 57 | 77 |
| `cz/100_2001.jsonl` | 100/2001 Sb. (EIA): §§ 9f, 11, 12, 13 (per odstavec) | 19 | 35 |

Total exported to `web/data/corpus.json`: 225 provision versions (no fixtures).

## How valid_from / valid_to were determined

### DE: gesetze-im-internet.de: current version only
- URLs: https://www.gesetze-im-internet.de/atg/xml.zip (retrieved 2026-12-02T12:49Z), https://www.gesetze-im-internet.de/uvpg/xml.zip (2026-12-02T12:49Z).
- The portal serves only the current consolidated text, with no per-§ history.
- `valid_from` = the XML `builddate` (the day BfJ generated that consolidated text): AtG **2026-08-18** (builddate 20260818215511), UVPG **2026-11-18** (builddate 20261118220005).
  Portal notes, section 3: amendments are worked into the text only once they enter into force. So the wording is attested as in force on that day.
  **This is a lower bound, not the date the provision last changed.** The wording may be older, but this source cannot prove it.
- Stand stated in the files: AtG "Neugefasst durch Bek. v. 15.7.1985 I 1565; zuletzt geändert durch Art. 16 G v. 22.7.2026 I Nr. 224".
  UVPG "Neugefasst durch Bek. v. 18.3.2021 I 540; zuletzt geändert durch Art. 3 G v. 30.9.2026 I Nr. 286; Änderung durch Art. 5 G v. 13.10.2026 I Nr. 304 textlich nachgewiesen, dokumentarisch noch nicht abschließend bearbeitet".
- `valid_to` = None. A later re-ingest must first set `valid_to` on these records (Corpus.load rejects overlaps).
- Historic German versions would need the Bundesgesetzblatt amending acts. NeuRIS (https://testphase.rechtsinformationen.bund.de/v1/legislation) was checked: it has expression ELIs but `temporalCoverage` is null, so it gives no in-force dates.

### EU: CELLAR: original + consolidated versions, dates from CELLAR metadata
- Text: http://publications.europa.eu/resource/celex/{CELEX} with `Accept-Language: deu` (retrieved 2026-12-02T12:52–12:53Z). Records link to https://eur-lex.europa.eu/legal-content/DE/TXT/?uri=CELEX:{CELEX}.
- Dates: the CELLAR SPARQL endpoint (https://publications.europa.eu/webapi/rdf/sparql, `cdm:resource_legal_date_entry-into-force`, `cdm:resource_legal_in-force`) lists every consolidated version and its entry-into-force date:
  - 2009/71/Euratom (32009L0071): in force **2009-07-22**; only consolidated version 02009L0071-20140814 (amended by 2014/87/Euratom, in force **2014-08-14**); in force flag = 1.
  - 2011/92/EU (32011L0092): in force **2012-02-17**; only consolidated version 02011L0092-20140515 (amended by 2014/52/EU, in force **2014-05-15**); in force flag = 1.
  The script stops if CELLAR lists a different set of consolidated versions, so a new consolidation cannot be silently missed.
- Which Articles changed is taken from the Publications Office's consolidation markers (▼M1 = 2014/87 resp. 2014/52) in the consolidated text. A text comparison against the OJ original is printed as a cross-check, and it agreed for every Article.
  - Amended Article: OJ original text valid [original EIF, consolidation date), consolidated text valid [consolidation date, open).
  - Inserted Article (2009/71 Art. 8a–8e; 2011/92 Art. 8a): valid from the consolidation date.
  - Unchanged Article (2009/71 Art. 1): one record valid from the original EIF.
- These are EU-level in-force dates. Member-state transposition deadlines (e.g. 2014/52: 16 May 2017) are a separate fact.
- Language: German only. The corpus key `jurisdiction:act_id:provision_id` (`Provision.key` in schemas.py) has no language part. So Czech or English versions of the same Article would be rejected as overlapping versions. Adding them needs `language` in the key (schema change; not made here).

### CZ: e-Sbírka: full version history from the portal
- API: `https://e-sbirka.gov.cz/sbr-cache/dokumenty-sbirky/{stale-url}/historie` lists every consolidated version (znění) with `datumUcinnostiZneniOd` / `datumUcinnostiZneniDo` (inclusive) and the amending acts.
  `/fragmenty?cisloStranky=N` gives each version's text. Retrieved 2026-12-02T12:57–13:00Z.
- Versions used: all effective versions (MINULE, AKTUALNI, BUDOUCI = already published future version). The never-effective first version (MINULE_NEUCINNE) is skipped.
  - 263/2016 Sb.: all 9 effective versions, 2017-01-01 (first effective day) … 2027-01-01 (BUDOUCI, zákon 215/2026 Sb.). Full history.
  - 100/2001 Sb.: 15 versions, 2013-01-01 … 2027-01-01 (BUDOUCI). The walk goes back to the version before 39/2015 Sb. (effective 2015-04-01), so changes at 2015-04-01 are detected.
- For every provision, consecutive versions with identical wording are merged into one record.
  `valid_from` = first day of the earliest version in the run. `valid_to` = first day of the next version whose wording differs or that drops the provision (exclusive), or None.
  Every date is a version boundary published by e-Sbírka. The script asserts that each version ends the day before the next starts.
- **Lower bounds:** in 100/2001 Sb., the first record of §§ 11–13 starts at 2013-01-01 only because that is the oldest version fetched. Their wording may be older. All 263/2016 dates are exact (2017-01-01 is the act's first effective day).
- Real changes picked up, for example: 83/2025 Sb. (effective 2025-07-01) changed §§ 9, 16, 19, 21, 24, 46, 48 and příloha č. 1 of the Atomic Act. The letters of příloha č. 1 bod 1 were re-lettered, so c) meant "první fyzikální spouštění" before 2025-07-01 and "uvádění do provozu" after. 215/2026 Sb. changes § 9f and § 11 odst. 3 of 100/2001 Sb. from 2027-01-01.
- Future-version caveat: a BUDOUCI version can still be changed by another amendment before it takes effect. Re-ingest before relying on post-2027 dates.

## as_of proof on real law
`pipeline/scripts/prove_as_of.py` proves `as_of` on two real two-version provisions (and still runs the fixture proof):
- EU 2011/92/EU Art. 7 (transboundary): 2014-05-14 → OJ 2011 text; 2014-05-15 → text as amended by 2014/52/EU.
- CZ 263/2016 Sb. § 16 odst. 1 (application contents): 2025-06-30 → 2017 wording ("rodné číslo"); 2025-07-01 → wording after 83/2025 Sb. ("datum narození").
