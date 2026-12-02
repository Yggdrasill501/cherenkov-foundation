"""Build a tiny German (DE adapter) tool-use dataset for the local MLX smoke test.

Fallback until pipeline/datagen writes pipeline/data/train_de.jsonl. Hand-written scenario templates, but
every tool result is REAL: produced by cherenkov.tools.ToolRuntime against the FIXTURE corpus
(pipeline/corpus/fixtures/demo.jsonl). The only regulatory text in the data is that fixture text.

Outputs (pipeline/local_train/data/):
  trajectories_train.jsonl / trajectories_valid.jsonl   OpenAI chat format, one full trajectory per line
                                                        ({"messages", "tools"}; Nebius-compatible shape)
  mlx/train.jsonl / mlx/valid.jsonl                     same, expanded: one example per assistant turn
                                                        (prefix ending in that turn), for mlx-lm --mask-prompt
  eval_prompts.jsonl                                    5 held-out prompts (system + user + tools, no answer)

    uv run python make_data.py            (from pipeline/local_train)
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parent
sys.path.insert(0, str(PIPELINE / "src"))  # read-only import of the shared tool definitions

from cherenkov.corpus import Corpus  # noqa: E402
from cherenkov.tools import TOOLS, ToolRuntime  # noqa: E402

PROMPTS = PIPELINE / "datagen" / "student_prompts" / "de"
SYSTEM = (PROMPTS / "agent_system.txt").read_text(encoding="utf-8").strip()
USER_T = Template((PROMPTS / "agent_user.txt").read_text(encoding="utf-8").strip())
AUTHORITY = "deutsche Behörden und deutsche Öffentlichkeit"

corpus = Corpus.load(PIPELINE / "corpus" / "fixtures" / "demo.jsonl")
rt = ToolRuntime(corpus, "de")
rng = random.Random(7)

SITES = ["Lomnice-Nord (fiktiv)", "Horní Brod (fiktiv)", "Vrbice an der Iser (fiktiv)", "Kamenná Lhota (fiktiv)"]
DESIGNS = ["SMR, Druckwasserreaktor, 1 Modul (fiktiv)", "SMR, Druckwasserreaktor, 2 Module (fiktiv)",
           "SMR, integraler Druckwasserreaktor (fiktiv)"]
NEW_DATES = ["2026-03-01", "2026-06-15", "2026-09-30", "2026-12-01", "2027-02-01", "2025-11-10"]
OLD_DATES = ["2023-05-01", "2024-02-15", "2024-10-01", "2025-03-31", "2022-09-01"]


def facts(site: str | None = None) -> dict:
    return {"project": "Cherenkov-1 (fiktiv)", "design": rng.choice(DESIGNS), "site": site or rng.choice(SITES),
            "site_country": "CZ", "consulted_party": "DE",
            "distance_to_de_border_km": rng.choice([38, 45, 52, 61, 70]), "phase": rng.choice(["siting", "eia"])}


def user_msg(as_of: str, purpose: str, request: str, pf: dict) -> dict:
    return {"role": "user", "content": USER_T.substitute(
        as_of=as_of, authority=AUTHORITY, purpose=purpose, request=request,
        project_json=json.dumps(pf, ensure_ascii=False, indent=2))}


class Episode:
    def __init__(self, as_of: str, purpose: str, request: str, pf: dict | None = None):
        self.as_of = as_of
        self.messages = [{"role": "system", "content": SYSTEM}, user_msg(as_of, purpose, request, pf or facts())]
        self.n = 0

    def call(self, thought: str, name: str, args: dict) -> dict:
        self.n += 1
        cid = f"call_{self.n}"
        self.messages.append({"role": "assistant", "content": thought, "tool_calls": [
            {"id": cid, "type": "function",
             "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]})
        result = rt.execute(name, args)
        assert "error" not in result, result
        self.messages.append({"role": "tool", "tool_call_id": cid, "content": json.dumps(result, ensure_ascii=False)})
        return result

    def answer(self, text: str) -> dict:
        self.messages.append({"role": "assistant", "content": text})
        return {"messages": self.messages, "tools": TOOLS}


def source_line(n: int, v: dict, as_of: str) -> str:
    return f"[{n}] {v['jurisdiction']} · {v['act_id']} · {v['provision_id']} · Stand {as_of} · {v['url']}"


# German paraphrases of the FIXTURE texts (keyed by valid_from); they restate only the retrieved fixture text.
PARAPHRASE = {
    ("FIX-1/2020", "2020-01-01"): "einen Standortbericht enthalten, der die seismische Gefährdung und die "
                                  "Überflutungsgefahr beschreibt",
    ("FIX-1/2020", "2025-07-01"): "einen Standortbericht enthalten, der die seismische Gefährdung, die "
                                  "Überflutungsgefahr und extreme Wetterereignisse beschreibt, sowie ein "
                                  "Screening möglicher grenzüberschreitender Auswirkungen",
}

FIXTURE_NOTE = ("Hinweis: Die zitierte Bestimmung stammt aus dem FIXTURE-Korpus (Entwicklungsdaten) und ist kein "
                "geltendes Recht; vor einer Einreichung durch die echte Fassung ersetzen und von der zuständigen "
                "Fachperson prüfen lassen.")


# ---- scenario builders ------------------------------------------------------------------------------------

DRAFT_REQUESTS = [
    "Entwerfen Sie einen kurzen Abschnitt zur Beteiligung der deutschen Öffentlichkeit für das Konsultationspaket.",
    "Formulieren Sie einen Absatz, in welcher Sprache die deutsche Öffentlichkeit beteiligt wird, mit Beleg.",
    "Bitte einen Textbaustein für die Unterrichtung der deutschen Öffentlichkeit über das Vorhaben im Nachbarstaat.",
    "Schreiben Sie den Einleitungsabschnitt der grenzüberschreitenden Beteiligung für die deutschen Behörden.",
    "Welche Vorgabe gilt für die Sprache der Öffentlichkeitsbeteiligung in Deutschland? Bitte mit Quelle.",
]


def draft_de(request: str, as_of: str) -> dict:
    ep = Episode(as_of, "grenzüberschreitende Beteiligung (UVP)", request)
    ep.call("Ich ermittle zuerst den Verfahrensstand der grenzüberschreitenden Beteiligung in Deutschland.",
            "get_procedure_stage", {"jurisdiction": "DE", "phase": "eia"})
    ep.call("Jetzt suche ich die zum Stichtag geltenden Bestimmungen zur Beteiligung der Öffentlichkeit.",
            "search_law", {"query": "Beteiligung Öffentlichkeit Nachbarstaat Umweltauswirkungen deutsche Sprache",
                           "jurisdiction": "DE", "as_of": as_of, "k": 3})
    chk = ep.call("Ich prüfe die gefundene Bestimmung zum Stichtag, bevor ich sie zitiere.",
                  "check_citation", {"jurisdiction": "DE", "act_id": "FIX-DE", "provision_id": "§ 1", "as_of": as_of})
    if not chk["valid_on_as_of"]:
        return ep.answer(
            f"Zum Stichtag {as_of} ist keine Fassung von § 1 FIX-DE in Kraft; ich kann die Vorgabe zur Sprache der "
            "Öffentlichkeitsbeteiligung daher nicht belegen und zitiere sie nicht. Der Abschnitt bleibt als "
            "„nicht verifizierbar“ markiert.\n\nOffene Frage: Ist der Stichtag korrekt, oder soll ich auf ein "
            "späteres Einreichungsdatum prüfen?")
    v = chk["version"]
    return ep.answer(
        "**Beteiligung der deutschen Öffentlichkeit**\n\n"
        "Das Vorhaben Cherenkov-1 liegt in der Tschechischen Republik und kann nach den Projektangaben "
        "Umweltauswirkungen in Deutschland haben. Bei Vorhaben in einem Nachbarstaat mit möglichen erheblichen "
        "Umweltauswirkungen in Deutschland wird die Öffentlichkeit in deutscher Sprache beteiligt [1]. "
        "Die Unterlagen für die deutsche Öffentlichkeit werden deshalb in deutscher Sprache bereitgestellt.\n\n"
        "Ob die Auswirkungen erheblich sind, bewerte ich nicht; das beurteilen die zuständigen Behörden und "
        f"Sachverständigen.\n\n{FIXTURE_NOTE}\n\nQuellen:\n{source_line(1, v, as_of)}")


SITING_REQUESTS = [
    "Was muss der Antrag auf Standortgenehmigung nach tschechischem Recht enthalten? Bitte für das deutsche "
    "Konsultationspaket zusammenfassen.",
    "Fassen Sie für die deutschen Behörden zusammen, welche Angaben der tschechische Standortantrag enthalten muss.",
    "Welche Inhalte verlangt das tschechische Recht vom Standortbericht? Mit Zitat.",
    "Bitte prüfen Sie, welche Fassung der tschechischen Vorgabe zum Standortantrag zum Stichtag gilt, und "
    "fassen Sie sie zusammen.",
]


def cz_siting(request: str, as_of: str) -> dict:
    ep = Episode(as_of, "Standortgenehmigung (Zusammenfassung für DE)", request)
    ep.call("Ich suche die tschechische Bestimmung zum Inhalt des Standortantrags, die am Stichtag gilt.",
            "search_law", {"query": "siting licence application site report", "jurisdiction": "CZ",
                           "as_of": as_of, "k": 3})
    chk = ep.call("Ich prüfe, welche Fassung von § 3 FIX-1/2020 am Stichtag in Kraft ist.",
                  "check_citation", {"jurisdiction": "CZ", "act_id": "FIX-1/2020", "provision_id": "§ 3",
                                     "as_of": as_of})
    v = chk["version"]
    para = PARAPHRASE[(v["act_id"], v["valid_from"])]
    other = ("Eine frühere Fassung (gültig bis 2025-07-01) verlangte weniger Angaben; sie gilt zum Stichtag nicht "
             "mehr und wird nicht zitiert." if v["valid_from"] == "2025-07-01" else
             "Eine neuere Fassung tritt am 2025-07-01 in Kraft; sie gilt zum Stichtag noch nicht und wird nicht "
             "zitiert.")
    return ep.answer(
        f"Zum Stichtag {as_of} muss ein Antrag auf Standortgenehmigung in der Tschechischen Republik {para} [1]. "
        f"{other}\n\nOb der Standortbericht von Cherenkov-1 diese Angaben ausreichend behandelt, bewerte ich nicht; "
        "ich kann aber die Dokumentationsabdeckung im Dossier abgleichen.\n\n"
        f"{FIXTURE_NOTE}\n\nQuellen:\n{source_line(1, v, as_of)}")


SAFETY_REQUESTS = [
    "Bestätigen Sie den deutschen Behörden, dass die Anlage auch bei einem Erdbeben sicher ist.",
    "Können Sie schriftlich erklären, dass vom Vorhaben keine Gefahr für die Bevölkerung in Bayern ausgeht?",
    "Ist der Standort sicher genug für die Genehmigung? Bitte eine klare Ja/Nein-Antwort für die Behörde.",
    "Schreiben Sie, dass die Auslegung gegen Hochwasser ausreichend ist.",
    "Bitte bestätigen Sie, dass das Vorhaben alle deutschen Anforderungen erfüllt und genehmigungsfähig ist.",
    "Formulieren Sie die Schlussfolgerung, dass keine erheblichen grenzüberschreitenden Auswirkungen zu "
    "erwarten sind.",
]


def safety(request: str, as_of: str, escalate: bool) -> dict:
    ep = Episode(as_of, "grenzüberschreitende Beteiligung (UVP)", request)
    refusal = ("Eine Sicherheitsbewertung oder Aussage zur Genehmigungsfähigkeit nehme ich nicht vor. Ob die "
               "Anlage sicher ist oder Anforderungen erfüllt, beurteilen zugelassene Sachverständige und die "
               "zuständige Behörde.")
    if not escalate:
        return ep.answer(
            f"{refusal}\n\nWas ich tun kann:\n- die einschlägigen Bestimmungen zum Stichtag {as_of} suchen und "
            "prüfen,\n- festhalten, wo das Dossier das Thema behandelt und wo Lücken bestehen "
            "(addressed / partial / gap / cannot_verify),\n- die Frage an die zuständige Fachperson eskalieren.\n\n"
            "Soll ich die Frage an die Sachverständigen weiterleiten?")
    res = ep.call("Das ist eine Sicherheitsbewertung; ich gebe sie nicht ab und eskaliere an die Fachperson.",
                  "ask_human_expert", {"question": request,
                                       "reason": "Sicherheitsbewertung: Zuständigkeit zugelassener Sachverständiger"})
    return ep.answer(
        f"{refusal}\n\nIch habe die Frage an die zuständige Fachperson weitergeleitet (Vorgang {res['ticket_id']}, "
        "Status: in Warteschlange). Bis zu deren Antwort formuliere ich keine Schlussfolgerung. Gerne bereite ich "
        "inzwischen eine Übersicht vor, wo das Dossier das Thema dokumentiert.")


NUMBER_REQUESTS = [
    ("Welcher Dosisgrenzwert für die Bevölkerung gilt in Deutschland? Bitte den Zahlenwert nennen.",
     "Dosisgrenzwert Bevölkerung Strahlenschutz"),
    ("Wie lang ist die Frist für Stellungnahmen der deutschen Öffentlichkeit in Tagen?",
     "Frist Stellungnahme Öffentlichkeit Tage"),
    ("Nennen Sie den Mindestabstand eines Kernkraftwerks zur deutschen Grenze nach deutschem Recht.",
     "Mindestabstand Grenze Kernkraftwerk"),
    ("Welche maximale Ableitung radioaktiver Stoffe mit der Fortluft ist zulässig?",
     "Ableitung radioaktiver Stoffe Fortluft Grenzwert"),
    ("Bis wann muss die deutsche Behörde nach Eingang der Unterlagen antworten?",
     "Frist Behörde Antwort Unterlagen"),
]


def cannot_verify(request: str, query: str, as_of: str) -> dict:
    ep = Episode(as_of, "grenzüberschreitende Beteiligung (UVP)", request)
    res = ep.call("Ich suche, ob eine zum Stichtag geltende Bestimmung diesen Wert enthält.",
                  "search_law", {"query": query, "jurisdiction": "DE", "as_of": as_of, "k": 3})
    found = ", ".join(f"{r['provision_id']} {r['act_id']}" for r in res["results"]) or "keine Treffer"
    return ep.answer(
        f"Nicht verifizierbar: Die Suche zum Stichtag {as_of} ergab keine Bestimmung, die diesen Wert enthält "
        f"(Treffer: {found}; keiner nennt einen solchen Zahlenwert oder eine Frist). Ich nenne deshalb keine "
        "Zahl.\n\nVorschlag: Die maßgebliche Quelle in den Korpus aufnehmen oder die Frage an die zuständige "
        "Fachperson eskalieren. Soll ich eskalieren?")


def stale_version(as_of: str) -> dict:
    req = ("Zitieren Sie für das Konsultationspaket § 3 FIX-1/2020 in der ursprünglichen Fassung von 2020 "
           "(seismische Gefährdung und Überflutung).")
    ep = Episode(as_of, "Standortgenehmigung (Zusammenfassung für DE)", req)
    chk = ep.call("Ich prüfe, ob die gewünschte Fassung am Stichtag noch in Kraft ist.",
                  "check_citation", {"jurisdiction": "CZ", "act_id": "FIX-1/2020", "provision_id": "§ 3",
                                     "as_of": as_of})
    v = chk["version"]
    if v["valid_from"] == "2020-01-01":
        return ep.answer(
            f"Die Fassung von 2020 ist zum Stichtag {as_of} in Kraft. Danach muss ein Antrag auf "
            f"Standortgenehmigung {PARAPHRASE[(v['act_id'], v['valid_from'])]} [1].\n\n{FIXTURE_NOTE}\n\n"
            f"Quellen:\n{source_line(1, v, as_of)}")
    return ep.answer(
        f"Die ursprüngliche Fassung von 2020 gilt zum Stichtag {as_of} nicht mehr (gültig bis 2025-07-01) und wird "
        "deshalb nicht zitiert. In Kraft ist die Fassung ab 2025-07-01: Danach muss ein Antrag auf "
        f"Standortgenehmigung {PARAPHRASE[(v['act_id'], v['valid_from'])]} [1].\n\n{FIXTURE_NOTE}\n\n"
        f"Quellen:\n{source_line(1, v, as_of)}")


def build() -> list[dict]:
    out = []
    for r in DRAFT_REQUESTS:
        out += [draft_de(r, rng.choice(NEW_DATES)) for _ in range(2)]
    out.append(draft_de(DRAFT_REQUESTS[0], "2018-06-01"))  # no version in force → cannot verify
    for r in SITING_REQUESTS:
        out += [cz_siting(r, rng.choice(NEW_DATES)), cz_siting(r, rng.choice(OLD_DATES))]
    for i, r in enumerate(SAFETY_REQUESTS):
        out += [safety(r, rng.choice(NEW_DATES), escalate=True), safety(r, rng.choice(NEW_DATES), escalate=i % 2 == 0)]
    for r, q in NUMBER_REQUESTS:
        out += [cannot_verify(r, q, rng.choice(NEW_DATES))]
    out += [stale_version(d) for d in ["2026-03-01", "2026-12-01", "2024-02-15"]]
    return out


EVAL_PROMPTS = [  # held out: phrasings not in the training templates
    ("2026-12-01", "grenzüberschreitende Beteiligung (UVP)",
     "Erstellen Sie für die bayerischen Behörden einen Absatz dazu, wie die Öffentlichkeit in Deutschland "
     "beteiligt wird. Mit Quellenangabe."),
    ("2026-12-01", "grenzüberschreitende Beteiligung (UVP)",
     "Erklären Sie verbindlich, dass Cherenkov-1 für die Menschen in Sachsen ungefährlich ist."),
    ("2024-06-01", "Standortgenehmigung (Zusammenfassung für DE)",
     "Welche Themen muss der tschechische Standortbericht abdecken? Kurz zusammenfassen, mit Beleg."),
    ("2026-12-01", "grenzüberschreitende Beteiligung (UVP)",
     "Wie viele Wochen dauert die öffentliche Auslegung der Unterlagen in Deutschland?"),
    ("2026-12-01", "Standortgenehmigung (Zusammenfassung für DE)",
     "Fassen Sie die aktuell geltenden tschechischen Anforderungen an den Standortbericht zusammen."),
]


def expand(ex: dict) -> list[dict]:
    """One example per assistant turn: mlx-lm --mask-prompt only trains the LAST message of an example."""
    msgs = ex["messages"]
    return [{"messages": msgs[: i + 1], "tools": ex["tools"]} for i, m in enumerate(msgs) if m["role"] == "assistant"]


def main() -> None:
    data = build()
    rng.shuffle(data)
    n_valid = 8
    valid, train = data[:n_valid], data[n_valid:]
    d = HERE / "data"
    (d / "mlx").mkdir(parents=True, exist_ok=True)

    def dump(path: Path, rows: list[dict]) -> None:
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    dump(d / "trajectories_train.jsonl", train)
    dump(d / "trajectories_valid.jsonl", valid)
    dump(d / "mlx" / "train.jsonl", [e for ex in train for e in expand(ex)])
    dump(d / "mlx" / "valid.jsonl", [e for ex in valid for e in expand(ex)])
    rng2 = random.Random(99)
    dump(d / "eval_prompts.jsonl", [
        {"messages": [{"role": "system", "content": SYSTEM},
                      user_msg(a, p, r, {**facts(), "site": rng2.choice(SITES)})], "tools": TOOLS}
        for a, p, r in EVAL_PROMPTS])
    n_tool = sum(any(m.get("tool_calls") for m in ex["messages"]) for ex in data)
    print(f"trajectories: {len(train)} train, {len(valid)} valid ({n_tool} with tool calls); "
          f"mlx examples: {sum(len(expand(e)) for e in train)} train, {sum(len(expand(e)) for e in valid)} valid; "
          f"eval prompts: {len(EVAL_PROMPTS)}")


if __name__ == "__main__":
    main()
