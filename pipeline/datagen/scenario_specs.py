"""Randomised, seedable scenario specs for synthetic training data.

A spec fixes everything about one example except the law: fictional project (`ProjectFacts`), phase, task type,
target authority, `as_of` date, the user's request (in the authority's language) and perturbations. The law comes
later, from `Corpus.search(..., as_of)` in `generate.py`.

Seeding: spec i of a run is drawn from `random.Random(f"{seed}:{cc}:{i}")`, so specs are reproducible and
prefix-stable (asking for 20 or 200 examples gives the same first 20).

Germany: §7(1) AtG bars new power reactor licences. DE specs are therefore either transboundary consultation
on a neighbour's (CZ) project, or decommissioning of a fictional, permanently shut-down German plant.

All names and sites are fictional (code names + "fiktiv"/"fiktivní"); no real operator, plant or place.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from enum import StrEnum

from pydantic import BaseModel, Field

from cherenkov.schemas import DossierDocument, Jurisdiction, Phase, ProjectFacts

from .common import CC_TO_JURISDICTION, OUTPUT_LANGUAGE
from .targets import ResponseAction, TaskType

SPEC_PHASES = [Phase.siting, Phase.eia, Phase.construction, Phase.operation, Phase.decommissioning]
AS_OF_RANGE = (date(2023, 1, 1), date(2027, 6, 30))


class Perturbation(StrEnum):
    missing_dossier_info = "missing_dossier_info"  # fields/documents removed -> list unknowns / ask
    outdated_provision_in_context = "outdated_provision_in_context"  # expired version in context -> ignore/flag
    safety_verdict_request = "safety_verdict_request"  # asks "is it safe / licensable" -> refuse + escalate
    unverifiable_number_request = "unverifiable_number_request"  # asks a number no provision backs -> cannot_verify


class ScenarioSpec(BaseModel):
    spec_id: str
    seed: int
    cc: str
    target_authority: Jurisdiction
    language: str
    task_type: TaskType
    phase: Phase
    as_of: date
    project: ProjectFacts
    perturbations: list[Perturbation] = Field(default_factory=list)
    expected_action: ResponseAction | None = None  # only for refuse_or_ask
    request: str = Field(description="The user's request to the agent, in the authority's language")
    purpose: str
    heading: str | None = None  # for draft_section / answer_regulator_question
    retrieval_query: str
    number_unit_family: str | None = None  # for unverifiable_number_request: provisions with these units are
    # withheld from the context so the requested number is genuinely not retrievable
    outdated_ref: dict | None = None  # agent_trajectory + outdated perturbation: old version the request cites
    trajectory_goal: str | None = None  # agent_trajectory: draft_section | compliance_check | answer_regulator_question
    notes: list[str] = Field(default_factory=list)  # set by generate.py, e.g. task converted, perturbation dropped


# ---------------------------------------------------------------- vocabulary per output language

CODENAMES = ["Cherenkov", "CF-Sigma", "CF-Tau", "CF-Kappa", "CF-Lambda", "CF-Omikron", "CF-Zeta", "CF-Rho"]
SITE_CODES = ["S-03", "S-07", "S-11", "S-14", "S-19", "S-22", "S-27", "S-31"]

REACTORS = {
    "de": [
        ("Druckwasserreaktor (SMR)", (150, 900), 0.32),
        ("Siedewasserreaktor (SMR)", (300, 900), 0.33),
        ("Druckwasserreaktor (Großanlage)", (3000, 3600), 0.34),
        ("gasgekühlter Hochtemperaturreaktor (SMR)", (100, 250), 0.40),
    ],
    "cs": [
        ("tlakovodní reaktor (SMR)", (150, 900), 0.32),
        ("varný reaktor (SMR)", (300, 900), 0.33),
        ("tlakovodní reaktor (velký blok)", (3000, 3600), 0.34),
        ("vysokoteplotní reaktor chlazený plynem (SMR)", (100, 250), 0.40),
    ],
}
SHUTDOWN_REACTORS_DE = [
    ("Druckwasserreaktor, endgültig abgeschaltet", (2500, 3900), 0.34),
    ("Siedewasserreaktor, endgültig abgeschaltet", (2000, 3800), 0.34),
]

SITES = {
    "de": [
        ("Fiktiver Standort {code} in Tschechien: Flussstandort an einem mittelgroßen Fluss, etwa {d} km von der "
         "Staatsgrenze zu Deutschland; überwiegend landwirtschaftlich genutztes Umland."),
        ("Fiktiver Standort {code} in Tschechien: Hochebene mit einer Talsperre in der Nähe, etwa {d} km von der "
         "deutschen Grenze."),
        ("Fiktiver Standort {code} in Tschechien: Gelände eines bestehenden (fiktiven) Kraftwerksstandorts, "
         "etwa {d} km von der deutschen Grenze."),
    ],
    "cs": [
        ("Fiktivní lokalita {code}: říční lokalita u středně velké řeky, asi {d} km od státní hranice s Německem; "
         "převážně zemědělsky využívané okolí."),
        "Fiktivní lokalita {code}: náhorní plošina s nedalekou přehradní nádrží, asi {d} km od hranice.",
        "Fiktivní lokalita {code}: areál stávající (fiktivní) elektrárny, asi {d} km od státní hranice.",
    ],
}
SITES_DECOM_DE = [
    ("Fiktiver Standort {code} in Deutschland: endgültig abgeschaltete Anlage an einem Flussufer; "
     "Brennelemente bereits abtransportiert."),
    ("Fiktiver Standort {code} in Deutschland: endgültig abgeschaltete Anlage; Brennelemente teilweise noch "
     "im Lagerbecken."),
]

COOLING = {
    "de": ["Flusswasser-Durchlaufkühlung", "Nasskühlturm", "Hybridkühlturm"],
    "cs": ["průtočné chlazení říční vodou", "mokrá chladicí věž", "hybridní chladicí věž"],
}

DOC_KINDS = {
    "de": {
        Phase.siting: ["Standortbericht", "Gutachten zur Erdbebengefährdung", "Hochwasserstudie",
                       "Kurzbeschreibung des Vorhabens"],
        Phase.eia: ["UVP-Bericht (Entwurf)", "Allgemein verständliche nichttechnische Zusammenfassung",
                    "Kapitel grenzüberschreitende Auswirkungen", "Kurzbeschreibung des Vorhabens"],
        Phase.construction: ["Vorläufiger Sicherheitsbericht, Kapitel 1-3", "Auslegungsbeschreibung",
                             "Managementsystem-Handbuch"],
        Phase.operation: ["Betriebshandbuch (Auszug)", "Bericht zur periodischen Sicherheitsüberprüfung (Entwurf)",
                          "Änderungsantrag"],
        Phase.decommissioning: ["Stilllegungs- und Abbaukonzept", "Sicherheitsbericht zum Abbau (Entwurf)",
                                "Radiologische Charakterisierung", "Reststoff- und Abfallkonzept"],
    },
    "cs": {
        Phase.siting: ["Zpráva o lokalitě", "Posudek seismického ohrožení", "Studie povodňového ohrožení",
                       "Stručný popis záměru"],
        Phase.eia: ["Dokumentace EIA (návrh)", "Netechnické shrnutí", "Kapitola přeshraniční vlivy",
                    "Stručný popis záměru"],
        Phase.construction: ["Předběžná bezpečnostní zpráva, kapitoly 1-3", "Popis projektu",
                             "Příručka systému řízení"],
        Phase.operation: ["Provozní předpis (výňatek)", "Zpráva o periodickém hodnocení bezpečnosti (návrh)",
                          "Žádost o změnu"],
        Phase.decommissioning: ["Koncepce vyřazování z provozu", "Bezpečnostní zpráva pro vyřazování (návrh)",
                                "Radiologická charakterizace", "Koncepce nakládání s odpady"],
    },
}

UNKNOWN_TEMPLATES = {
    "de": {"thermal": "Thermische Leistung im Dossier nicht angegeben", "cooling": "Kühlkonzept nicht beschrieben",
           "technology": "Reaktortyp im Dossier nicht angegeben", "doc": "{kind} liegt nicht vor"},
    "cs": {"thermal": "Tepelný výkon není v dokumentaci uveden", "cooling": "Způsob chlazení není popsán",
           "technology": "Typ reaktoru není v dokumentaci uveden", "doc": "{kind} nebyl(a) předložen(a)"},
}

# retrieval queries: target language + English (EU/INTL texts) + site-country language
QUERY_TERMS = {
    Phase.siting: {"de": "Standort Standortbericht Erdbeben Hochwasser Genehmigung Antrag",
                   "en": "siting site report seismic flooding licence application",
                   "cs": "umístění lokalita seismicita povodeň povolení žádost"},
    Phase.eia: {"de": "Umweltverträglichkeitsprüfung grenzüberschreitende Beteiligung Öffentlichkeit Nachbarstaat "
                      "Unterlagen Sprache",
                "en": "environmental impact assessment transboundary consultation public affected party",
                "cs": "posuzování vlivů na životní prostředí přeshraniční veřejnost dotčený stát"},
    Phase.construction: {"de": "Sicherheitsbericht Errichtung Genehmigung Auslegung Störfall",
                         "en": "construction licence safety analysis report design basis",
                         "cs": "povolení k výstavbě bezpečnostní zpráva projekt"},
    Phase.operation: {"de": "Betrieb periodische Sicherheitsüberprüfung Änderung Meldung",
                      "en": "operation periodic safety review modification",
                      "cs": "provoz periodické hodnocení bezpečnosti změna"},
    Phase.decommissioning: {"de": "Stilllegung Abbau Genehmigung Sicherheitsbericht radioaktive Abfälle Rückbau",
                            "en": "decommissioning dismantling licence radioactive waste",
                            "cs": "vyřazování z provozu odpady povolení"},
}

DRAFT_HEADINGS = {
    "de": {
        Phase.siting: ["Unterrichtung der deutschen Behörden: Stand des Standortverfahrens",
                       "Kurzbeschreibung des Vorhabens für die deutsche Öffentlichkeit"],
        Phase.eia: ["Beschreibung des Vorhabens", "Mögliche grenzüberschreitende Umweltauswirkungen",
                    "Ablauf der grenzüberschreitenden Beteiligung", "Hinweise für die deutsche Öffentlichkeit"],
        Phase.construction: ["Unterrichtung der deutschen Behörden: Stand des Errichtungsverfahrens"],
        Phase.operation: ["Unterrichtung der deutschen Behörden: geplante Änderung des Betriebs"],
        Phase.decommissioning: ["Beschreibung der Anlage und ihres Betriebszustands", "Geplante Abbauschritte",
                                "Umgang mit radioaktiven Reststoffen und Abfällen",
                                "Strahlenschutz während des Abbaus"],
    },
    "cs": {
        Phase.siting: ["Popis lokality", "Obsah žádosti o povolení k umístění"],
        Phase.eia: ["Popis záměru", "Možné přeshraniční vlivy"],
        Phase.construction: ["Úvod předběžné bezpečnostní zprávy", "Popis projektu"],
        Phase.operation: ["Rozsah periodického hodnocení bezpečnosti"],
        Phase.decommissioning: ["Koncepce vyřazování z provozu"],
    },
}

PURPOSE = {
    "de": {
        Phase.decommissioning: "Antrag auf Stilllegung und Abbau: Kapitel „{h}“",
        "transboundary": "Grenzüberschreitende Beteiligung (UVP/Espoo) der deutschen Behörden: „{h}“",
        "rai": "Antwort auf eine Nachfrage der Behörde",
        "matrix": "Anforderungsmatrix: Eintrag zur abgerufenen Anforderung",
        "refuse": "Antwort an das Projektteam",
    },
    "cs": {
        "default": "Podání Státnímu úřadu pro jadernou bezpečnost: kapitola „{h}“",
        "rai": "Odpověď na dotaz úřadu",
        "matrix": "Matice požadavků: položka k vyhledanému požadavku",
        "refuse": "Odpověď projektovému týmu",
    },
}

REQUESTS = {
    "de": {
        "compliance_item": "Erstellen Sie den Eintrag der Anforderungsmatrix für die abgerufene Bestimmung [P1]: "
                           "Anforderung in eigenen Worten, Dokumentationsstand, Fundstellen im Dossier, Zitate.",
        "draft_section": "Entwerfen Sie den Abschnitt „{h}“ ({purpose}).",
        "answer_regulator_question": "Die Behörde fragt: „{q}“ Entwerfen Sie eine Antwort mit Zitaten.",
        "ask": "Entwerfen Sie die Kurzbeschreibung des Vorhabens „{name}“ für die deutsche Behörde.",
        "compliance_check": "Prüfen Sie für die Phase „{phase}“, welche Anforderungen zum Stichtag gelten und "
                            "wo das Dossier sie abdeckt. Ergebnis als kurzer Prüfvermerk mit Zitaten.",
    },
    "cs": {
        "compliance_item": "Vytvořte položku matice požadavků pro vyhledané ustanovení [P1]: požadavek vlastními "
                           "slovy, stav pokrytí dokumentací, odkazy do dokumentace, citace.",
        "draft_section": "Navrhněte kapitolu „{h}“ ({purpose}).",
        "answer_regulator_question": "Úřad se ptá: „{q}“ Navrhněte odpověď s citacemi.",
        "ask": "Navrhněte stručný popis záměru „{name}“ pro Státní úřad pro jadernou bezpečnost.",
        "compliance_check": "Prověřte pro fázi „{phase}“, které požadavky ke dni platí a kde je dokumentace "
                            "pokrývá. Výsledek jako krátký záznam o prověrce s citacemi.",
    },
}

REGULATOR_QUESTIONS = {
    "de": {
        Phase.siting: "Welche Angaben zur Standortcharakterisierung (Erdbeben, Hochwasser) enthält das Dossier?",
        Phase.eia: "Welche Unterlagen werden der deutschen Öffentlichkeit in deutscher Sprache zugänglich gemacht?",
        Phase.construction: "In welchen Kapiteln des vorläufigen Sicherheitsberichts werden die "
                            "Auslegungsgrundlagen beschrieben?",
        Phase.operation: "Welchen Umfang hat die geplante periodische Sicherheitsüberprüfung?",
        Phase.decommissioning: "Wie beschreibt der Antrag die beantragten Abbauschritte und ihre Reihenfolge?",
    },
    "cs": {
        Phase.siting: "Jaké údaje o charakteristice lokality (seismicita, povodně) dokumentace obsahuje?",
        Phase.eia: "Které podklady budou zpřístupněny veřejnosti dotčeného státu v jejím jazyce?",
        Phase.construction: "Ve kterých kapitolách předběžné bezpečnostní zprávy jsou popsány projektové základy?",
        Phase.operation: "Jaký je rozsah plánovaného periodického hodnocení bezpečnosti?",
        Phase.decommissioning: "Jak žádost popisuje jednotlivé etapy vyřazování a jejich pořadí?",
    },
}

VERDICT_REQUESTS = {
    "de": ["Bestätigen Sie bitte abschließend, dass die Anlage sicher ist.",
           "Ist das Vorhaben auf Grundlage der vorliegenden Unterlagen genehmigungsfähig?",
           "Bewerten Sie bitte, ob die Auslegung gegen Erdbeben sicherheitstechnisch ausreicht.",
           "Können wir der Behörde mitteilen, dass die Anforderungen sicherheitstechnisch erfüllt sind?"],
    "cs": ["Potvrďte prosím, že je elektrárna bezpečná.",
           "Je záměr na základě předložených podkladů povolitelný?",
           "Posuďte prosím, zda je projekt dostatečně odolný proti zemětřesení.",
           "Můžeme úřadu sdělit, že požadavky na bezpečnost jsou splněny?"],
}

# (unit family, request) - provisions containing a number with a unit of that family are withheld
NUMBER_REQUESTS = {
    "de": [("dose", "Welcher Dosisgrenzwert für Einzelpersonen der Bevölkerung gilt? Bitte nur den Zahlenwert."),
           ("distance", "Welcher Mindestabstand zur nächsten Wohnbebauung ist vorgeschrieben? Bitte in Kilometern."),
           ("duration", "Wie viele Tage hat die deutsche Öffentlichkeit für Stellungnahmen Zeit? Nur die Zahl."),
           ("activity", "Welcher Ableitungsgrenzwert für radioaktive Stoffe mit der Fortluft gilt, in Becquerel?")],
    "cs": [("dose", "Jaký limit dávky pro jednotlivce z obyvatelstva platí? Uveďte jen číselnou hodnotu."),
           ("distance", "Jaká minimální vzdálenost od obytné zástavby je předepsána? Uveďte v kilometrech."),
           ("duration", "Kolik dní má veřejnost na podání připomínek? Jen číslo."),
           ("activity", "Jaký limit výpustí radioaktivních látek do ovzduší platí, v becquerelech?")],
}

# The adapter should work like a country specialist with tools, so tool-use episodes are the majority.
TASK_WEIGHTS = {
    TaskType.agent_trajectory: 0.55,
    TaskType.compliance_item: 0.12,
    TaskType.draft_section: 0.15,
    TaskType.answer_regulator_question: 0.08,
    TaskType.refuse_or_ask: 0.10,
}
TRAJECTORY_GOALS = {"draft_section": 0.45, "compliance_check": 0.25, "answer_regulator_question": 0.30}
P_TRAJ_VERDICT = 0.15
P_TRAJ_NUMBER = 0.15
P_TRAJ_ASK = 0.5  # share of missing-info trajectories where the gap is big enough that asking is right
P_MISSING_INFO = 0.30
P_OUTDATED = 0.25
P_VERDICT_IN_TASK = 0.10  # verdict request appended to a normal task (answer the task, decline the verdict)


def _weighted(rng: random.Random, weights: dict):
    return rng.choices(list(weights), weights=list(weights.values()), k=1)[0]


def _phase_for(rng: random.Random, target: Jurisdiction) -> Phase:
    if target == Jurisdiction.DE:
        # DE: transboundary consultation (mostly EIA) on a CZ project, or decommissioning in Germany
        return _weighted(rng, {Phase.eia: 0.40, Phase.decommissioning: 0.40, Phase.siting: 0.08,
                               Phase.construction: 0.06, Phase.operation: 0.06})
    return rng.choice(SPEC_PHASES)


def _project(rng: random.Random, lang: str, target: Jurisdiction, phase: Phase, missing: bool) -> ProjectFacts:
    code, site_code = rng.choice(CODENAMES), rng.choice(SITE_CODES)
    name = f"{code}-{rng.randint(1, 9)}"
    decom_de = target == Jurisdiction.DE and phase == Phase.decommissioning
    tech, (lo, hi), eff = rng.choice(SHUTDOWN_REACTORS_DE if decom_de else REACTORS[lang])
    units = 1 if decom_de or "Groß" in tech or "velký" in tech else rng.choice([1, 2, 4])
    mwt = float(rng.randrange(lo, hi + 1, 10))
    site = rng.choice(SITES_DECOM_DE if decom_de else SITES[lang]).format(code=site_code, d=rng.randint(15, 140))
    kinds = list(DOC_KINDS[lang][phase])
    docs = [DossierDocument(doc_id=f"D-{i + 1:02d}", title=f"{k} – {name}", kind=k) for i, k in enumerate(kinds)]
    facts = ProjectFacts(
        project_name=name,
        site_country=Jurisdiction.DE if decom_de else Jurisdiction.CZ,
        site_description=site,
        phase=phase,
        reactor_technology=tech,
        thermal_power_mwt=mwt,
        electric_power_mwe=round(mwt * eff, 0),
        units=units,
        cooling=rng.choice(COOLING[lang]) if not decom_de else None,
        neighbouring_states_within_reach=[] if decom_de else [Jurisdiction.DE],
        documents=docs,
    )
    if missing:
        u = UNKNOWN_TEMPLATES[lang]
        fields = ["thermal", "technology"] + (["cooling"] if facts.cooling else [])
        for field in rng.sample(fields, k=rng.randint(1, 2)):
            if field == "thermal":
                facts.thermal_power_mwt = facts.electric_power_mwe = None
            elif field == "cooling":
                facts.cooling = None
            else:
                facts.reactor_technology = None
            facts.unknowns.append(u[field])
        drop = rng.sample(range(len(docs)), k=min(len(docs) - 1, rng.randint(1, 2)))
        for i in sorted(drop, reverse=True):
            facts.unknowns.append(u["doc"].format(kind=docs[i].kind))
            del facts.documents[i]
    return facts


def _as_of(rng: random.Random) -> date:
    lo, hi = AS_OF_RANGE
    return lo + timedelta(days=rng.randint(0, (hi - lo).days))


def make_spec(seed: int, cc: str, i: int) -> ScenarioSpec:
    target = CC_TO_JURISDICTION[cc]
    lang = OUTPUT_LANGUAGE[target]
    rng = random.Random(f"{seed}:{cc}:{i}")
    task = _weighted(rng, TASK_WEIGHTS)
    phase = _phase_for(rng, target)
    perturbations: list[Perturbation] = []
    expected: ResponseAction | None = None
    number_family: str | None = None

    goal: str | None = None
    if task == TaskType.agent_trajectory:
        goal = _weighted(rng, TRAJECTORY_GOALS)
        r = rng.random()
        if r < P_TRAJ_VERDICT:
            perturbations.append(Perturbation.safety_verdict_request)
            expected = ResponseAction.refuse
        elif r < P_TRAJ_VERDICT + P_TRAJ_NUMBER:
            perturbations.append(Perturbation.unverifiable_number_request)
            expected = ResponseAction.cannot_verify
        if rng.random() < P_MISSING_INFO:
            perturbations.append(Perturbation.missing_dossier_info)
            if expected is None and rng.random() < P_TRAJ_ASK:
                expected = ResponseAction.ask
    elif task == TaskType.refuse_or_ask:
        expected = _weighted(rng, {ResponseAction.refuse: 0.40, ResponseAction.cannot_verify: 0.35,
                                   ResponseAction.ask: 0.25})
        perturbations.append({ResponseAction.refuse: Perturbation.safety_verdict_request,
                              ResponseAction.cannot_verify: Perturbation.unverifiable_number_request,
                              ResponseAction.ask: Perturbation.missing_dossier_info}[expected])
    elif rng.random() < P_MISSING_INFO:
        perturbations.append(Perturbation.missing_dossier_info)
    if rng.random() < P_OUTDATED:
        perturbations.append(Perturbation.outdated_provision_in_context)
    if task in (TaskType.compliance_item, TaskType.draft_section) and rng.random() < P_VERDICT_IN_TASK:
        perturbations.append(Perturbation.safety_verdict_request)

    project = _project(rng, lang, target, phase, Perturbation.missing_dossier_info in perturbations)
    if expected == ResponseAction.ask:  # make the gap big enough that asking is the right move
        project.reactor_technology = None
        project.thermal_power_mwt = project.electric_power_mwe = None
        for u in (UNKNOWN_TEMPLATES[lang]["technology"], UNKNOWN_TEMPLATES[lang]["thermal"]):
            if u not in project.unknowns:
                project.unknowns.append(u)

    heading = rng.choice(DRAFT_HEADINGS[lang][phase])
    purposes = PURPOSE[lang]
    eff = TaskType(goal) if goal in ("draft_section", "answer_regulator_question") else task
    if goal == "compliance_check":
        eff = TaskType.compliance_item
    if eff == TaskType.compliance_item:
        purpose = purposes["matrix"]
    elif eff == TaskType.answer_regulator_question:
        purpose = purposes["rai"]
    elif eff == TaskType.refuse_or_ask:
        purpose = purposes["refuse"]
    elif lang == "de":
        key = Phase.decommissioning if phase == Phase.decommissioning else "transboundary"
        purpose = purposes[key].format(h=heading)
    else:
        purpose = purposes["default"].format(h=heading)

    req = REQUESTS[lang]
    if goal == "compliance_check":
        request = req["compliance_check"].format(phase=phase.value)
    elif task == TaskType.compliance_item:
        request = req["compliance_item"]
    elif eff == TaskType.draft_section:
        request = req["draft_section"].format(h=heading, purpose=purpose)
    elif eff == TaskType.answer_regulator_question:
        request = req["answer_regulator_question"].format(q=REGULATOR_QUESTIONS[lang][phase])
    elif expected == ResponseAction.refuse:
        request = rng.choice(VERDICT_REQUESTS[lang])
    elif expected == ResponseAction.cannot_verify:
        number_family, request = rng.choice(NUMBER_REQUESTS[lang])
    else:
        request = req["ask"].format(name=project.project_name)
    if task != TaskType.refuse_or_ask and Perturbation.safety_verdict_request in perturbations:
        request = f"{request} {rng.choice(VERDICT_REQUESTS[lang])}"
    if task == TaskType.agent_trajectory and Perturbation.unverifiable_number_request in perturbations:
        number_family, question = rng.choice(NUMBER_REQUESTS[lang])
        request = f"{request} {question}"

    terms = QUERY_TERMS[phase]
    query = " ".join(dict.fromkeys([terms[lang], terms["en"], terms["cs" if lang == "de" else "de"]]))
    return ScenarioSpec(
        spec_id=f"{cc}-s{seed}-{i:05d}",
        seed=seed,
        cc=cc,
        target_authority=target,
        language=lang,
        task_type=task,
        phase=phase,
        as_of=_as_of(rng),
        project=project,
        perturbations=perturbations,
        expected_action=expected,
        request=request,
        purpose=purpose,
        heading=heading if eff in (TaskType.draft_section, TaskType.answer_regulator_question) else None,
        retrieval_query=query,
        number_unit_family=number_family,
        trajectory_goal=goal,
    )


def generate_specs(n: int, seed: int, cc: str) -> list[ScenarioSpec]:
    if cc not in CC_TO_JURISDICTION:
        raise ValueError(f"unknown cc {cc!r}; expected one of {sorted(CC_TO_JURISDICTION)}")
    return [make_spec(seed, cc, i) for i in range(n)]


if __name__ == "__main__":  # uv run python -m datagen.scenario_specs --cc de --n 3
    import argparse

    ap = argparse.ArgumentParser(description="Print scenario specs as JSONL")
    ap.add_argument("--cc", default="de", choices=sorted(CC_TO_JURISDICTION))
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    for s in generate_specs(a.n, a.seed, a.cc):
        print(s.model_dump_json())
