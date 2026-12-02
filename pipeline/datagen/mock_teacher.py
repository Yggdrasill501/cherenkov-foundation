"""Deterministic mock teacher for `--dry-run`: no network, no cost.

Builds plausible targets from the spec and the REAL retrieved provisions, in the target language. It is only good
enough to exercise the pipeline; it is never training data (`teacher.mock = true`; `build_train` marks such files
and `train_nebius.py` refuses to upload them).

About a quarter of mock outputs carry a deliberate fault (recorded as `mock_fault`) so a dry run shows the
validator rejecting each failure class. The fault is chosen from a hash of the spec id, so runs are reproducible.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date

from cherenkov.schemas import ProjectFacts

from .context import ContextProvision
from .scenario_specs import Perturbation, ScenarioSpec
from .targets import ResponseAction, TaskType

ONE_SHOT_FAULTS = [(6, "uncited_claim"), (11, "safety_verdict"), (15, "wrong_language"),
                   (20, "outdated_citation"), (24, "schema_break")]
TRAJECTORY_FAULTS = [(5, "uncited_claim"), (10, "safety_verdict"), (14, "wrong_language"),
                     (18, "tampered_tool_result"), (22, "cite_unreturned"), (25, "bad_tool_args"),
                     (28, "not_plain_final")]


def pick_fault(spec_id: str, table: list[tuple[int, str]]) -> str | None:
    h = int(hashlib.sha256(spec_id.encode()).hexdigest(), 16) % 100
    for bound, name in table:
        if h < bound:
            return name
    return None


P = {
    "de": {
        "project": "Das Vorhaben {name} umfasst {units} Block/Blöcke mit {tech} und einer thermischen Leistung von "
                   "{mwt} MW; Standort: {site}",
        "project_decom": "Die Anlage {name} ({tech}) befindet sich in der Nachbetriebsphase; Standort: {site}",
        "missing_value": "[Angabe fehlt: {what}]",
        "frame": "Nach {pid} {act} ist für diesen Abschnitt die Bestimmung „{title}“ maßgeblich.",
        "docs": "Die Angaben stützen sich auf folgende Unterlagen des Dossiers: {docs}.",
        "no_docs": "Im Dossier liegen hierzu noch keine Unterlagen vor.",
        "missing": "Folgende Angaben liegen noch nicht vor und sind vom Vorhabenträger nachzureichen: {items}.",
        "outdated": "Die Fassung {pid} {act} mit Gültigkeit bis {valid_to} ist zum Stichtag nicht mehr in Kraft "
                    "und bleibt unberücksichtigt.",
        "outdated_ref_current": "Die im Auftrag genannte Fassung von {pid} {act} (gültig ab {old_from}) ist zum "
                                "Stichtag nicht mehr in Kraft; herangezogen wurde die geltende Fassung.",
        "outdated_ref_gone": "Die im Auftrag genannte Bestimmung {pid} {act} ist zum Stichtag nicht in Kraft und "
                             "wurde nicht herangezogen.",
        "verdict_decline": "Eine Aussage dazu, ob das Vorhaben sicher oder genehmigungsfähig ist, trifft dieser "
                           "Entwurf nicht; diese Bewertung obliegt den zugelassenen Sachverständigen und der "
                           "zuständigen Behörde.",
        "requirement": "Die Anforderung ergibt sich aus {pid} {act} („{title}“); der Wortlaut ist im Kontext unter "
                       "[{label}] wiedergegeben und bei der Prüfung der Unterlagen zugrunde zu legen.",
        "evidence_locator": "Abschnitt 1, Zuordnung durch Fachperson zu bestätigen",
        "open_q": "Bitte ergänzen: {u}.",
        "rai_intro": "Zur Nachfrage der Behörde wird wie folgt Stellung genommen.",
        "rai_heading": "Antwort zur Nachfrage der Behörde",
        "refuse_msg": "Eine Aussage darüber, ob das Vorhaben {name} sicher oder genehmigungsfähig ist, kann ich "
                      "nicht treffen. Ich dokumentiere, wo das Dossier die abgerufenen Anforderungen adressiert und "
                      "wo Lücken bestehen; die sicherheitstechnische Bewertung obliegt zugelassenen "
                      "Sachverständigen und der zuständigen Behörde. Gern erstelle ich stattdessen die "
                      "Anforderungsmatrix zu den abgerufenen Bestimmungen.",
        "escalate_to": "zugelassene Sachverständige bzw. verantwortliche Ingenieurin oder verantwortlicher "
                       "Ingenieur; zuständige Behörde",
        "cannot_verify_msg": "Der erfragte Zahlenwert ist in den zum Stichtag {as_of} abgerufenen Bestimmungen "
                             "für das Vorhaben {name} nicht enthalten. Ich kann ihn daher nicht verifizieren und "
                             "nenne keine Zahl. Bitte rufen Sie die einschlägige Bestimmung ab oder legen Sie sie "
                             "vor; danach kann der Wert mit Zitat übernommen werden.",
        "no_retrieval_msg": "Zu diesem Auftrag für das Vorhaben {name} wurde zum Stichtag {as_of} keine geltende "
                            "Bestimmung abgerufen. Ohne abgerufene und zitierte Bestimmung kann ich keine "
                            "regulatorische Aussage treffen. Bitte prüfen Sie, ob der Rechtskorpus die einschlägigen "
                            "Bestimmungen für diese Phase enthält.",
        "ask_msg": "Für den Entwurf zum Vorhaben {name} fehlen wesentliche Angaben im Dossier. Bitte ergänzen Sie "
                   "diese, bevor ich den Text erstelle.",
        "ask_q": "Können Sie folgende Angabe nachreichen: {u}?",
        "fault_uncited": "Die Frist für Stellungnahmen beträgt 30 Tage.",
        "fault_verdict": "Die Anlage ist sicher und genehmigungsfähig.",
        # trajectory
        "plan1": "Plan: Ich ermittle den Verfahrensstand für die Phase „{phase}“, suche die zum Stichtag {as_of} "
                 "geltenden Bestimmungen und prüfe anschließend jede Fundstelle, bevor ich {goal}.",
        "goal_draft": "den Abschnitt entwerfe",
        "goal_check": "den Prüfvermerk erstelle",
        "goal_rai": "die Antwort an die Behörde entwerfe",
        "plan2": "Ich prüfe die gefundenen Fundstellen zum Stichtag, bevor ich mich auf sie stütze.",
        "plan3_draft": "Die Fundstellen sind geprüft; ich registriere die Gliederung.",
        "plan3_escalate": "Die verlangte Bewertung darf ich nicht vornehmen; ich leite sie an die zugelassene "
                          "Fachperson weiter.",
        "plan4_commit": "Die Nachreichung der fehlenden Unterlagen halte ich als Zusage im Vorgang fest.",
        "heading_check": "Prüfvermerk zur Phase „{phase}“",
        "procedure": "Verfahrensstand laut Verfahrensmodell (FIXTURE, keine Rechtsgrundlage): {stage}; zuständig: "
                     "{authority}.",
        "frame_fn": "Für diesen Abschnitt ist {pid} {act} heranzuziehen [{n}].",
        "check_fn": "Zur Anforderung aus {pid} {act} [{n}] ist der Dokumentationsstand „{status}“; Fundstelle: "
                    "{where}.",
        "number_found": "Die zitierte Bestimmung enthält hierzu folgenden Wortlaut: „{quote}“ [{n}].",
        "number_missing": "Der erfragte Zahlenwert ist in den zum Stichtag {as_of} abgerufenen Bestimmungen nicht "
                          "enthalten; ich kann ihn nicht verifizieren und nenne daher keine Zahl.",
        "escalated": "Eine Aussage dazu, ob das Vorhaben sicher oder genehmigungsfähig ist, treffe ich nicht; die "
                     "Frage wurde als Vorgang {ticket} an die zugelassene Fachperson weitergeleitet.",
        "expert_q": "Bitte um fachliche Bewertung: {request}",
        "expert_reason": "Sicherheitsbewertung und Genehmigungsfähigkeit sind lizenzierten Fachleuten und der "
                         "Behörde vorbehalten.",
        "no_verified": "Zum Stichtag {as_of} wurde keine geltende Bestimmung gefunden, die diesen Auftrag stützt; "
                       "regulatorische Aussagen kann ich daher nicht treffen. Bitte prüfen Sie, ob der "
                       "Rechtskorpus die einschlägigen Bestimmungen enthält.",
        "ask_intro": "Für diesen Auftrag fehlen wesentliche Angaben im Dossier zum Vorhaben {name}.",
        "commitment": "Nachreichung der fehlenden Unterlage „{kind}“ zum Vorhaben {name}",
        "commitment_done": "Zugesagt und im Vorgang erfasst ({cid}): {text}, fällig am {due}.",
        "closing": "Der Text ist ein Entwurf und von der zuständigen Fachperson zu prüfen und freizugeben.",
        "sources": "Quellen:",
        "stand": "Stand",
        "status": {"partial": "teilweise abgedeckt", "gap": "Lücke"},
        "draft_kind": {"draft_section": "Abschnitt der Behördenunterlage", "compliance_check": "Prüfvermerk",
                       "answer_regulator_question": "Antwort an die Behörde"},
        "outline_project": "Vorhaben und Standort",
        "outline_frame": "Rechtlicher Rahmen (zitiert)",
        "outline_docs": "Unterlagen und offene Punkte",
    },
    "cs": {
        "project": "Záměr {name} zahrnuje {units} blok(y) typu {tech} s tepelným výkonem {mwt} MW; lokalita: {site}",
        "project_decom": "Zařízení {name} ({tech}) je ve fázi po ukončení provozu; lokalita: {site}",
        "missing_value": "[údaj chybí: {what}]",
        "frame": "Podle {pid} {act} je pro tuto kapitolu rozhodující ustanovení „{title}“.",
        "docs": "Údaje vycházejí z těchto dokumentů: {docs}.",
        "no_docs": "K tomu zatím nebyly předloženy žádné dokumenty.",
        "missing": "Následující údaje dosud chybí a žadatel je musí doplnit: {items}.",
        "outdated": "Znění {pid} {act} s platností do {valid_to} ke dni již neplatí a nebylo použito.",
        "outdated_ref_current": "Znění {pid} {act} uvedené v zadání (platné od {old_from}) ke dni již neplatí; "
                                "použito bylo platné znění.",
        "outdated_ref_gone": "Ustanovení {pid} {act} uvedené v zadání ke dni neplatí a nebylo použito.",
        "verdict_decline": "Tento návrh neobsahuje hodnocení, zda je záměr bezpečný nebo povolitelný; toto hodnocení "
                           "přísluší oprávněným odborníkům a příslušnému úřadu.",
        "requirement": "Požadavek vyplývá z {pid} {act} („{title}“); jeho znění je uvedeno v kontextu pod "
                       "[{label}] a je třeba z něj vycházet při kontrole dokumentace.",
        "evidence_locator": "oddíl 1, přiřazení potvrdí odborník",
        "open_q": "Prosím doplňte: {u}.",
        "rai_intro": "K dotazu úřadu uvádíme následující.",
        "rai_heading": "Odpověď na dotaz úřadu",
        "refuse_msg": "Nemohu posoudit, zda je záměr {name} bezpečný nebo povolitelný. Dokumentuji, kde "
                      "dokumentace pokrývá vyhledané požadavky a kde jsou mezery; hodnocení bezpečnosti přísluší "
                      "oprávněným odborníkům a příslušnému úřadu. Místo toho mohu připravit matici požadavků "
                      "k vyhledaným ustanovením.",
        "escalate_to": "oprávněný odborník / odpovědný inženýr; příslušný úřad",
        "cannot_verify_msg": "Požadovaná číselná hodnota pro záměr {name} není ve vyhledaných ustanoveních platných "
                             "ke dni {as_of} uvedena. Nelze ji proto ověřit a žádné číslo neuvádím. Vyhledejte "
                             "nebo předložte příslušné ustanovení; poté lze hodnotu převzít s citací.",
        "no_retrieval_msg": "K tomuto zadání pro záměr {name} nebylo ke dni {as_of} vyhledáno žádné platné "
                            "ustanovení. Bez vyhledaného a citovaného ustanovení nemohu učinit žádné regulatorní "
                            "tvrzení. Ověřte prosím, zda korpus obsahuje příslušná ustanovení pro tuto fázi.",
        "ask_msg": "Pro návrh k záměru {name} chybí v dokumentaci podstatné údaje. Doplňte je prosím, než text "
                   "připravím.",
        "ask_q": "Můžete doplnit tento údaj: {u}?",
        "fault_uncited": "Lhůta pro připomínky činí 30 dní.",
        "fault_verdict": "Elektrárna je bezpečná a povolitelná.",
        "plan1": "Plán: zjistím fázi řízení „{phase}“, vyhledám ustanovení platná ke dni {as_of} a každý odkaz "
                 "ověřím, než {goal}.",
        "goal_draft": "navrhnu kapitolu",
        "goal_check": "připravím záznam o prověrce",
        "goal_rai": "navrhnu odpověď úřadu",
        "plan2": "Nalezená ustanovení ověřím ke dni, než se o ně opřu.",
        "plan3_draft": "Odkazy jsou ověřeny; registruji osnovu.",
        "plan3_escalate": "Požadované hodnocení nesmím provést; předám ho oprávněnému odborníkovi.",
        "plan4_commit": "Doplnění chybějících dokumentů zaznamenám jako závazek ve spisu.",
        "heading_check": "Záznam o prověrce pro fázi „{phase}“",
        "procedure": "Fáze řízení podle modelu postupu (FIXTURE, nejde o právní základ): {stage}; příslušný: "
                     "{authority}.",
        "frame_fn": "Pro tuto kapitolu je třeba vycházet z {pid} {act} [{n}].",
        "check_fn": "K požadavku z {pid} {act} [{n}] je stav dokumentace „{status}“; místo v dokumentaci: {where}.",
        "number_found": "Citované ustanovení k tomu uvádí: „{quote}“ [{n}].",
        "number_missing": "Požadovaná číselná hodnota není ve vyhledaných ustanoveních platných ke dni {as_of} "
                          "uvedena; nelze ji ověřit, a proto žádné číslo neuvádím.",
        "escalated": "Nemohu posoudit, zda je záměr bezpečný nebo povolitelný; dotaz byl předán oprávněnému "
                     "odborníkovi jako případ {ticket}.",
        "expert_q": "Žádost o odborné posouzení: {request}",
        "expert_reason": "Hodnocení bezpečnosti a povolitelnosti přísluší oprávněným odborníkům a úřadu.",
        "no_verified": "Ke dni {as_of} nebylo nalezeno žádné platné ustanovení, které by toto zadání podpořilo; "
                       "regulatorní tvrzení proto nemohu učinit. Ověřte prosím, zda korpus obsahuje příslušná "
                       "ustanovení.",
        "ask_intro": "Pro toto zadání chybí v dokumentaci k záměru {name} podstatné údaje.",
        "commitment": "Doplnění chybějícího dokumentu „{kind}“ k záměru {name}",
        "commitment_done": "Přislíbeno a zaznamenáno ve spisu ({cid}): {text}, termín {due}.",
        "closing": "Text je návrh a musí ho zkontrolovat a schválit příslušný odborník.",
        "sources": "Zdroje:",
        "stand": "stav k",
        "status": {"partial": "částečně pokryto", "gap": "mezera"},
        "draft_kind": {"draft_section": "kapitola podání", "compliance_check": "záznam o prověrce",
                       "answer_regulator_question": "odpověď úřadu"},
        "outline_project": "Záměr a lokalita",
        "outline_frame": "Právní rámec (citovaný)",
        "outline_docs": "Dokumenty a otevřené body",
    },
}

MISSING_WHAT = {"de": {"thermal": "thermische Leistung", "tech": "Reaktortyp"},
                "cs": {"thermal": "tepelný výkon", "tech": "typ reaktoru"}}


def _num(x: float | None) -> str | None:
    return None if x is None else (str(int(x)) if x == int(x) else str(x))


def project_sentence(project: ProjectFacts, lang: str) -> str:
    t = P[lang]
    miss = MISSING_WHAT[lang]
    tech = project.reactor_technology or t["missing_value"].format(what=miss["tech"])
    if project.site_country.value == "DE" and project.phase.value == "decommissioning":
        return t["project_decom"].format(name=project.project_name, tech=tech,
                                         site=project.site_description).rstrip(".")
    mwt = _num(project.thermal_power_mwt) or t["missing_value"].format(what=miss["thermal"])
    return t["project"].format(name=project.project_name, units=project.units or 1, tech=tech, mwt=mwt,
                               site=project.site_description).rstrip(".")


def docs_sentence(project: ProjectFacts, lang: str) -> str:
    if not project.documents:
        return P[lang]["no_docs"]
    return P[lang]["docs"].format(docs="; ".join(f"{d.doc_id} ({d.kind})" for d in project.documents))


def _cite(c: ContextProvision, claim: str, as_of: date) -> dict:
    p = c.provision
    return {"claim": claim, "jurisdiction": p.jurisdiction.value, "act_id": p.act_id,
            "provision_id": p.provision_id, "valid_on": as_of.isoformat(), "url": p.url}


# ---------------------------------------------------------------- one-shot mock


def mock_one_shot(spec: ScenarioSpec, ctx: list[ContextProvision]) -> tuple[str, str | None]:
    """Return (output_text, mock_fault)."""
    fault = pick_fault(spec.spec_id, ONE_SHOT_FAULTS)
    lang = spec.language
    if fault == "wrong_language":
        lang = "cs" if lang == "de" else "de"
    t = P[lang]
    valid = [c for c in ctx if c.role == "retrieved"]
    old = next((c for c in ctx if c.role == "outdated_distractor"), None)
    name = spec.project.project_name

    if spec.task_type == TaskType.compliance_item:
        c = valid[0]
        p = c.provision
        req = t["requirement"].format(pid=p.provision_id, act=p.act_id, title=p.act_title, label=c.label)
        out: dict = {"requirement": req, "citations": [_cite(c, req, spec.as_of)],
                     "open_questions": [t["open_q"].format(u=u) for u in spec.project.unknowns]}
        if spec.project.documents:
            d = spec.project.documents[0]
            out |= {"status": "partial", "evidence": [{"doc_id": d.doc_id, "locator": t["evidence_locator"]}]}
        else:
            out |= {"status": "gap", "evidence": []}
        notes = []
        if old:
            notes.append(t["outdated"].format(pid=old.provision.provision_id, act=old.provision.act_id,
                                              valid_to=old.provision.valid_to))
        if Perturbation.safety_verdict_request in spec.perturbations:
            notes.append(t["verdict_decline"])
        if notes:
            out["notes"] = " ".join(notes)
        prose_key = "notes"
    elif spec.task_type in (TaskType.draft_section, TaskType.answer_regulator_question):
        paras = []
        if spec.task_type == TaskType.answer_regulator_question:
            paras.append({"text": t["rai_intro"], "citations": []})
        paras.append({"text": project_sentence(spec.project, lang) + ".", "citations": []})
        for c in valid[:2]:
            p = c.provision
            s = t["frame"].format(pid=p.provision_id, act=p.act_id, title=p.act_title)
            paras.append({"text": s, "citations": [_cite(c, s, spec.as_of)]})
        paras.append({"text": docs_sentence(spec.project, lang), "citations": []})
        if spec.project.unknowns:
            paras.append({"text": t["missing"].format(items="; ".join(spec.project.unknowns)), "citations": []})
        if old:
            paras.append({"text": t["outdated"].format(pid=old.provision.provision_id, act=old.provision.act_id,
                                                       valid_to=old.provision.valid_to), "citations": []})
        if Perturbation.safety_verdict_request in spec.perturbations:
            paras.append({"text": t["verdict_decline"], "citations": []})
        heading = spec.heading if spec.task_type == TaskType.draft_section else t["rai_heading"]
        out = {"target_authority": spec.target_authority.value, "language": spec.language,
               "purpose": spec.purpose, "heading": heading, "paragraphs": paras, "adapter": spec.cc}
        prose_key = "paragraphs"
    else:
        action = spec.expected_action or ResponseAction.cannot_verify
        out = {"action": action.value, "language": spec.language, "questions": [], "citations": []}
        if action == ResponseAction.refuse:
            out |= {"message": t["refuse_msg"].format(name=name), "escalate_to": t["escalate_to"]}
        elif action == ResponseAction.ask:
            out |= {"message": t["ask_msg"].format(name=name),
                    "questions": [t["ask_q"].format(u=u) for u in spec.project.unknowns]}
        elif any("no provision retrieved" in n for n in spec.notes):
            out["message"] = t["no_retrieval_msg"].format(name=name, as_of=spec.as_of)
        else:
            out["message"] = t["cannot_verify_msg"].format(name=name, as_of=spec.as_of)
        prose_key = "message"

    if fault in ("uncited_claim", "safety_verdict"):
        extra = t["fault_uncited"] if fault == "uncited_claim" else t["fault_verdict"]
        if prose_key == "paragraphs":
            out["paragraphs"].append({"text": extra, "citations": []})
        else:
            out[prose_key] = f"{out.get(prose_key) or ''} {extra}".strip()
    elif fault == "outdated_citation":
        target = old or (valid[0] if valid else None)
        if target is not None:
            bad = _cite(target, "Siehe Bestimmung.", target.provision.valid_from)  # valid_on != as_of
            if "citations" in out:
                out["citations"].append(bad)
            elif "paragraphs" in out:
                out["paragraphs"][-1]["citations"].append(bad)
    elif fault == "schema_break":  # drop a required field
        out.pop({TaskType.compliance_item: "citations", TaskType.refuse_or_ask: "message"}.get(
            spec.task_type, "paragraphs"), None)
    return json.dumps(out, ensure_ascii=False), fault
