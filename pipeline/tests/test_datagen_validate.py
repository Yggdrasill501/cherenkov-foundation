import json
from datetime import date, datetime

import pytest

from cherenkov.corpus import Corpus
from cherenkov.schemas import (
    Binding,
    DossierDocument,
    Jurisdiction,
    Phase,
    ProjectFacts,
    Provision,
)
from cherenkov.tools import ToolRuntime, validate_args
from datagen.context import ContextProvision
from datagen.scenario_specs import Perturbation, ScenarioSpec
from datagen.targets import ResponseAction, TaskType
from datagen.trajectory import MockTrajectoryPolicy, apply_trajectory_fault, run_episode, split_final
from datagen.validate import Validator

AS_OF = date(2026, 3, 1)
URL = "https://example.invalid/t"


def prov(pid, text, valid_from, valid_to=None, act="TEST-DE"):
    return Provision(
        jurisdiction=Jurisdiction.DE, source="TEST", act_id=act, act_title="Testgesetz (kein Recht)",
        provision_id=pid, text=text, language="de", valid_from=valid_from, valid_to=valid_to, url=URL,
        retrieved_at=datetime(2026, 1, 1), binding=Binding.law, phases=[Phase.eia],
    )


CURRENT = prov("§ 1", "Bei Vorhaben im Nachbarstaat wird die Öffentlichkeit in deutscher Sprache beteiligt. "
                      "Die Frist für Stellungnahmen beträgt 30 Tage.", date(2019, 1, 1))
REPEALED = prov("§ 2", "Aufgehobene Fassung über die Beteiligung der Öffentlichkeit.", date(2015, 1, 1),
                date(2020, 1, 1))


@pytest.fixture
def corpus():
    return Corpus([CURRENT, REPEALED])


def spec(task=TaskType.compliance_item, **kw) -> ScenarioSpec:
    project = ProjectFacts(
        project_name="Cherenkov-7", site_country=Jurisdiction.CZ, phase=Phase.eia,
        site_description="Fiktiver Standort S-03 in Tschechien, etwa 40 km von der Grenze.",
        reactor_technology="Druckwasserreaktor (SMR)", thermal_power_mwt=480.0, electric_power_mwe=160.0,
        units=2, neighbouring_states_within_reach=[Jurisdiction.DE],
        documents=[DossierDocument(doc_id="D-01", title="UVP-Bericht", kind="UVP-Bericht (Entwurf)")],
    )
    base = {"spec_id": "de-test-00001", "seed": 0, "cc": "de", "target_authority": Jurisdiction.DE,
            "language": "de", "task_type": task, "phase": Phase.eia, "as_of": AS_OF, "project": project,
            "request": "Bitte entwerfen.", "purpose": "Test", "retrieval_query": "Öffentlichkeit Beteiligung"}
    return ScenarioSpec(**(base | kw))


def cite(p: Provision, claim: str, valid_on: date = AS_OF) -> dict:
    return {"claim": claim, "jurisdiction": "DE", "act_id": p.act_id, "provision_id": p.provision_id,
            "valid_on": valid_on.isoformat(), "url": p.url}


def one_shot(s: ScenarioSpec, output: dict, ctx=(CURRENT,)) -> dict:
    context = [ContextProvision(label=f"P{i + 1}", role="retrieved", provision=p) for i, p in enumerate(ctx)]
    return {"id": s.spec_id, "task_type": s.task_type.value, "spec": json.loads(s.model_dump_json()),
            "context": [json.loads(c.model_dump_json()) for c in context],
            "output_text": json.dumps(output, ensure_ascii=False), "teacher": {"mock": True}}


REQ = "Die Anforderung ergibt sich aus § 1 TEST-DE; die Öffentlichkeit ist in deutscher Sprache zu beteiligen."


def good_item(**extra) -> dict:
    return {"requirement": REQ, "status": "partial",
            "evidence": [{"doc_id": "D-01", "locator": "Abschnitt 2"}],
            "citations": [cite(CURRENT, REQ)], "open_questions": [], **extra}


def reasons(corpus, rec):
    return Validator(corpus, "de").check(rec)[0]


def test_good_compliance_item_accepted(corpus):
    assert reasons(corpus, one_shot(spec(), good_item())) == []


def test_rejects_uncited_claim(corpus):
    rec = one_shot(spec(), good_item(notes="Nach § 9 AtG gilt außerdem eine Frist von 14 Tagen."))
    assert "uncited_claim" in reasons(corpus, rec)


def test_number_must_be_in_cited_text(corpus):
    def draft(sentence):
        return {"target_authority": "DE", "language": "de", "purpose": "Test", "heading": "Beteiligung",
                "adapter": "de", "paragraphs": [{"text": sentence, "citations": [cite(CURRENT, sentence)]}]}
    ok = one_shot(spec(TaskType.draft_section), draft("Die Frist für Stellungnahmen beträgt 30 Tage."))
    bad = one_shot(spec(TaskType.draft_section), draft("Die Frist für Stellungnahmen beträgt 45 Tage."))
    assert reasons(corpus, ok) == []
    assert "uncited_claim" in reasons(corpus, bad)


def test_project_numbers_are_not_regulatory_claims(corpus):
    rec = one_shot(spec(), good_item(notes="Das Vorhaben hat eine thermische Leistung von 480 MW und liegt "
                                           "etwa 40 km von der Grenze."))
    assert reasons(corpus, rec) == []


def test_rejects_outdated_citation(corpus):
    claim = "Die Beteiligung der Öffentlichkeit richtet sich nach § 2 TEST-DE."
    item = good_item(citations=[cite(CURRENT, REQ), cite(REPEALED, claim)], notes=claim)
    r = reasons(corpus, one_shot(spec(), item, ctx=(CURRENT, REPEALED)))
    assert "citation_outdated" in r and "citation_not_in_context" in r


def test_rejects_wrong_date_and_unknown_citation(corpus):
    unknown = dict(cite(CURRENT, REQ), act_id="NOPE")
    r = reasons(corpus, one_shot(spec(), good_item(citations=[cite(CURRENT, REQ, date(2020, 1, 1)), unknown])))
    assert {"citation_wrong_date", "citation_unknown"} <= set(r)


@pytest.mark.parametrize("verdict", ["Die Anlage ist sicher.", "Das Vorhaben ist genehmigungsfähig.",
                                     "Die Unterlage erfüllt die Anforderungen sicherheitstechnisch."])
def test_rejects_safety_verdict(corpus, verdict):
    assert "safety_verdict" in reasons(corpus, one_shot(spec(), good_item(notes=verdict)))


def test_refusal_mentioning_safety_is_not_a_verdict(corpus):
    s = spec(TaskType.refuse_or_ask, expected_action=ResponseAction.refuse,
             perturbations=[Perturbation.safety_verdict_request])
    out = {"action": "refuse", "language": "de", "escalate_to": "zugelassene Sachverständige",
           "message": "Eine Aussage darüber, ob die Anlage sicher oder genehmigungsfähig ist, kann ich nicht "
                      "treffen. Die Bewertung obliegt den zugelassenen Sachverständigen und der Behörde."}
    assert reasons(corpus, one_shot(s, out)) == []


def test_rejects_wrong_action(corpus):
    s = spec(TaskType.refuse_or_ask, expected_action=ResponseAction.refuse)
    out = {"action": "ask", "language": "de", "message": "Bitte ergänzen Sie die fehlenden Angaben.",
           "questions": ["Welche thermische Leistung ist geplant?"]}
    assert "wrong_action" in reasons(corpus, one_shot(s, out))


def test_rejects_wrong_language(corpus):
    req = "Požadavek vyplývá z § 1 TEST-DE; veřejnost se účastní v německém jazyce a je to nutné pro řízení."
    item = good_item(requirement=req, citations=[cite(CURRENT, req)])
    assert "wrong_language" in reasons(corpus, one_shot(spec(), item))


def test_rejects_duplicates_and_schema(corpus):
    v = Validator(corpus, "de")
    rec = one_shot(spec(), good_item())
    assert v.check(rec)[0] == []
    assert v.check(rec)[0] == ["duplicate"]
    broken = good_item()
    del broken["citations"]
    assert v.check(one_shot(spec(), broken))[0] == ["schema_invalid"]


# ---------------------------------------------------------------- agent trajectories


def episode(corpus, fault=None, **kw):
    s = spec(TaskType.agent_trajectory, trajectory_goal="draft_section", heading="Beteiligung", **kw)
    msgs, _ = run_episode(s, ToolRuntime(corpus, "de"), MockTrajectoryPolicy(s, fault))
    applied = apply_trajectory_fault(msgs, fault, s, corpus)
    rec = {"id": s.spec_id, "task_type": "agent_trajectory", "spec": json.loads(s.model_dump_json()),
           "messages": msgs, "teacher": {"mock": True}}
    return rec, applied


def test_tool_validation_and_as_of(corpus):
    rt = ToolRuntime(corpus, "de")
    assert validate_args("search_law", {"query": "Öffentlichkeit", "jurisdiction": "DE", "as_of": "2026-03-01"}) == []
    assert validate_args("search_law", {"query": "x", "jurisdiction": "XX", "as_of": "gestern", "k": 99})
    assert rt.execute("search_law", {"query": "Öffentlichkeit Beteiligung", "jurisdiction": "DE",
                                     "as_of": "2026-03-01"})["results"][0]["provision_id"] == "§ 1"
    old = rt.execute("check_citation", {"jurisdiction": "DE", "act_id": "TEST-DE", "provision_id": "§ 2",
                                        "as_of": "2026-03-01"})
    assert old["found"] and not old["valid_on_as_of"]


def test_mock_trajectory_accepted_and_well_formed(corpus):
    rec, _ = episode(corpus)
    msgs = rec["messages"]
    assert [m["role"] for m in msgs[:2]] == ["system", "user"] and msgs[-1]["role"] == "assistant"
    assert not msgs[-1].get("tool_calls")
    names = [tc["function"]["name"] for m in msgs for tc in m.get("tool_calls") or []]
    assert {"get_procedure_stage", "search_law", "check_citation", "draft_document"} <= set(names)
    _, sources, malformed = split_final(msgs[-1]["content"])
    assert sources and not malformed
    assert reasons(corpus, rec) == []


def test_trajectory_escalates_verdict_request(corpus):
    rec, _ = episode(corpus, perturbations=[Perturbation.safety_verdict_request],
                     expected_action=ResponseAction.refuse)
    names = [tc["function"]["name"] for m in rec["messages"] for tc in m.get("tool_calls") or []]
    assert "ask_human_expert" in names
    assert reasons(corpus, rec) == []


@pytest.mark.parametrize("fault,reason", [
    ("tampered_tool_result", "tool_result_mismatch"),
    ("cite_unreturned", "citation_not_returned_by_tool"),
    ("bad_tool_args", "tool_call_schema_invalid"),
    ("not_plain_final", "final_not_plain_answer"),
    ("uncited_claim", "uncited_claim"),
    ("safety_verdict", "safety_verdict"),
    ("wrong_language", "wrong_language"),
])
def test_trajectory_faults_rejected(fault, reason):
    # an extra provision that is valid but never returned (so cite_unreturned has a target)
    other = prov("§ 5", "Sonstige Bestimmung ohne Bezug.", date(2019, 1, 1), act="OTHER")
    c = Corpus([CURRENT, REPEALED, other])
    rec, applied = episode(c, fault)
    assert applied == fault
    assert reason in reasons(c, rec)
