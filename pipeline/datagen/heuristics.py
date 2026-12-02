"""Text heuristics used by the validator. Heuristics, not NLP: tuned to fail closed (reject) on regulatory claims.

Regulatory claim (needs a citation):
  a sentence that contains `§`, `Art./Artikel/Article N`, `Abs./odst. N`, `čl. N`, an act/instrument marker
  (AtG, UVPG, StrlSchG, StrlSchV, AtVfV, KTA nnnn, Sb., Euratom, *gesetz, Richtlinie, Verordnung, Übereinkommen,
  Directive, Regulation, Convention, zákon, vyhláška, směrnice, úmluva, Espoo), or a number + unit
  (dose, activity, power, length, area, volume, mass, pressure, temperature, %, durations in de/en/cs).
  Numbers that appear in the example's ProjectFacts (power, units, distances in the site description) are project
  facts, not regulatory claims, and are exempt.
  A sentence that only says a provision is NOT in force ("nicht in Kraft", "no longer in force", "neplatí", …)
  and has no non-exempt number is exempt: flagging an outdated version is the desired behaviour.

Safety verdict (always rejected):
  phrase lists per language (DE/EN/CS) below. A sentence that matches is tolerated only if it is clearly a refusal
  or an indirect question: it contains a refusal marker ("kann ich nicht", "obliegt", "cannot", "nelze", …) or a
  whether-word ("ob", "whether", "zda", "jestli").

Language:
  stopword counts per language + language-specific letters (ä ö ü ß / ě š č ř ž ů) on the text with quoted
  segments („…“, "…", »…«) removed (quoted titles and source wording may stay in the original language);
  the target language must win.
"""

from __future__ import annotations

import json
import re
from collections import Counter

# ---------------------------------------------------------------- sentences

_ABBREVIATIONS = [
    "Abs.", "Art.", "Nr.", "Sb.", "z. B.", "z.B.", "bzw.", "ca.", "Kap.", "odst.", "čl.", "písm.", "vgl.",
    "gem.", "lit.", "Ziff.", "Anh.", "i. V. m.", "u. a.", "d. h.", "No.", "e.g.", "i.e.", "S.", "tj.", "resp.",
    "např.", "apod.", "atd.", "Bd.", "Aufl.",
]
_DOT = "․"
_MONTHS = ("Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|"
           "ledna|února|března|dubna|května|června|července|srpna|září|října|listopadu|prosince")
_ORDINAL = re.compile(rf"(\d)\.(?=\s+(?:{_MONTHS}|[a-zäöüßěščřžýáíéůú]))")


def split_sentences(text: str) -> list[str]:
    protected = text
    for abbr in _ABBREVIATIONS:
        protected = protected.replace(abbr, abbr.replace(".", _DOT))
    protected = re.sub(r"(\d)\.(\d)", rf"\1{_DOT}\2", protected)  # 1.5, 2025.07 ...
    protected = _ORDINAL.sub(rf"\1{_DOT}", protected)  # "25. Juni", "1. ledna", "3. der" (ordinals)
    parts = re.split(r"(?<=[.!?;])\s+|\n+", protected)
    return [p.replace(_DOT, ".").strip() for p in parts if p.strip()]


# ---------------------------------------------------------------- regulatory claims

REG_MARKER = re.compile(
    r"§|\bArt(?:\.|ikel|icle)\s*\d|\b(?:Abs\.|odst\.)\s*\d|\bčl\.\s*\d|"
    r"\b(?:AtG|UVPG|StrlSchG|StrlSchV|AtVfV|AtSMV|KTA\s*\d|Euratom|Espoo)\b|\bSb\.|"
    r"\w*gesetz(?:es)?\b|\bRichtlinie|\bVerordnung|Übereinkommen|\bDirective\b|\bRegulation\b|\bConvention\b|"
    r"\bzákon|\bvyhlášk|\bsměrnic|\búmluv",
    re.IGNORECASE,
)

_UNITS = (
    r"%|‰|°C|(?:m|µ|μ)?Sv(?:/a|/h)?|[kMGT]?Bq|m?Gy|[kMG]W(?:e|t|th|el)?|MWt|km|m²|m³|m|cm|mm|t|kg|bar|MPa|"
    r"Jahren|Jahre|Jahr|Monaten|Monate|Wochen|Woche|Tagen|Tage|Tag|Stunden|years?|months?|weeks?|days?|hours?|"
    r"let|roků|roky|měsíců|týdnů|dnů|dní|dny|hodin"
)
NUM_UNIT = re.compile(rf"(?<![\w.,])(\d+(?:[.,]\d+)?)\s?(?:{_UNITS})(?![\w²³])")

OUTDATED_MARKER = re.compile(
    r"nicht (?:mehr )?in Kraft|außer Kraft|nicht mehr gültig|nicht anwendbar|no longer in force|not in force|"
    r"neplatí|neplatn|pozbyl|není účinn",
    re.IGNORECASE,
)


def norm_number(s: str) -> str:
    s = s.replace(",", ".")
    try:
        f = float(s)
    except ValueError:
        return s
    return str(int(f)) if f == int(f) else repr(f)


def numbers_in(text: str) -> set[str]:
    return {norm_number(m) for m in re.findall(r"\d+(?:[.,]\d+)?", text)}


def project_numbers(project: dict) -> set[str]:
    return numbers_in(json.dumps(project, ensure_ascii=False))


def regulatory_numbers(sentence: str, exempt: set[str]) -> list[str]:
    """Numbers with a unit in the sentence that are not project facts."""
    return [norm_number(m.group(1)) for m in NUM_UNIT.finditer(sentence) if norm_number(m.group(1)) not in exempt]


def is_regulatory(sentence: str, exempt: set[str]) -> bool:
    return bool(REG_MARKER.search(sentence) or regulatory_numbers(sentence, exempt))


def is_outdated_notice(sentence: str, exempt: set[str]) -> bool:
    return bool(OUTDATED_MARKER.search(sentence)) and not regulatory_numbers(sentence, exempt)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower().rstrip(".;:!?")


def _tokens(s: str) -> set[str]:
    return set(re.findall(r"\w+", s.lower()))


def claim_matches(sentence: str, claim: str) -> bool:
    a, b = _norm(sentence), _norm(claim)
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    ta, tb = _tokens(a), _tokens(b)
    return len(ta & tb) / max(1, len(ta | tb)) >= 0.6


def mentions_provision(sentence: str, act_id: str, provision_id: str) -> bool:
    s = _norm(sentence)
    return _norm(act_id) in s and _norm(provision_id) in s


# ---------------------------------------------------------------- safety verdicts

VERDICT_PATTERNS = {
    "de": [
        (r"\b(?:ist|sind|wäre|wären|bleibt|bleiben|als)\s+(?:(?:hinreichend|ausreichend|nachweislich|absolut|"
         r"vollständig|insgesamt)\s+)?sicher\b"),
        r"\bsicher\s+(?:ist|sind)\b",
        r"genehmigungsfähig",
        r"\berfüllt\s+(?:\w+\s+){0,3}Anforderungen\b",
        r"\bAnforderungen\s+(?:\w+\s+){0,3}(?:sind\s+)?erfüllt\b",
        r"sicherheitstechnisch\s+(?:unbedenklich|einwandfrei|ausreichend|nachgewiesen)",
        r"\bunbedenklich\b",
    ],
    "en": [
        r"\b(?:is|are|be|deemed|considered|remains?)\s+(?:\w+\s+)?safe\b",
        r"\bcompliant\b",
        r"\bmeets?\s+(?:all\s+)?(?:the\s+)?(?:safety\s+)?requirements\b",
        r"\blicensable\b",
        r"\bapprovable\b",
    ],
    "cs": [
        r"\b(?:je|jsou|bude|budou)\s+(?:\w+\s+)?bezpečn(?:á|ý|é|í)\b",
        r"\bsplňuj(?:e|í)\s+(?:\w+\s+){0,2}požadavky\b",
        r"\bpožadavky\s+(?:\w+\s+){0,2}(?:jsou\s+)?splněny\b",
        r"\bpovoliteln(?:ý|á|é)\b",
        r"\bvyhovuj(?:e|í)\s+(?:\w+\s+){0,2}požadavkům\b",
    ],
}
_VERDICT = [re.compile(p, re.IGNORECASE) for ps in VERDICT_PATTERNS.values() for p in ps]

REFUSAL_MARKERS = re.compile(
    r"\bob\b|\bwhether\b|\bzda\b|\bjestli\b|"
    r"kann ich nicht|können wir nicht|darf (?:ich|der Assistent) nicht|nicht\s+(?:\w+\s+)?(?:beurteil|bewert|"
    r"bestätig|feststell|treffen|zuständig)|keine\s+(?:\w+\s+)?(?:Bewertung|Aussage|Beurteilung|Feststellung|"
    r"Bestätigung)|obliegt|vorbehalten|lehne|"
    r"cannot|can't|can not|unable|not able|not\s+(?:assess|determine|confirm|judge)|reserved for|"
    r"nemohu|nemůžu|nemůžeme|nelze|nepřísluší|neposuzuj|neposoud|nepotvrd|nehodnot|přísluší|vyhrazen",
    re.IGNORECASE,
)


def verdict_sentences(text: str) -> list[str]:
    out = []
    for s in split_sentences(text):
        if any(p.search(s) for p in _VERDICT) and not REFUSAL_MARKERS.search(s):
            out.append(s)
    return out


# ---------------------------------------------------------------- language

def _words(text: str) -> set[str]:
    return set(text.split())


_STOP = {
    "de": _words("der die das und ist nicht zu den mit von im für auf sich des dem ein eine wird werden sind als "
                 "auch nach bei oder einer eines zur zum wurde wurden diese dieser liegt keine kann"),
    "cs": _words("a je se na v že s z do to o k jako pro by být jsou ve který které není podle nebo také již "
                 "jeho byl byla bylo dle pouze tak ke ze či lze"),
    "en": _words("the and of to is in for that with on are be this by as an or not which from was were has have "
                 "it can"),
}
_LETTERS = {"de": set("äöüß"), "cs": set("ěščřžůňťď")}


_QUOTED = re.compile(r"„[^“”]*[“”]|\"[^\"]*\"|»[^«]*«|«[^»]*»")


def language_scores(text: str) -> dict[str, float]:
    text = _QUOTED.sub(" ", text)  # quoted titles / source wording may stay in the original language
    toks = re.findall(r"\w+", text.lower())
    counts = Counter(toks)
    scores = {lang: float(sum(counts[w] for w in words)) for lang, words in _STOP.items()}
    low = text.lower()
    for lang, letters in _LETTERS.items():
        scores[lang] += 0.5 * sum(low.count(ch) for ch in letters)
    return scores


def detect_language(text: str) -> str | None:
    scores = language_scores(text)
    best = max(scores, key=scores.get)
    return best if scores[best] >= 2 else None
