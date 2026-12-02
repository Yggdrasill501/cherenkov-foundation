from cherenkov.schemas import Jurisdiction, Phase
from datagen.scenario_specs import Perturbation, generate_specs
from datagen.targets import ResponseAction, TaskType


def test_same_seed_same_specs():
    a = [s.model_dump() for s in generate_specs(30, 1, "de")]
    b = [s.model_dump() for s in generate_specs(30, 1, "de")]
    assert a == b


def test_different_seed_different_specs():
    a = [s.model_dump() for s in generate_specs(10, 1, "de")]
    b = [s.model_dump() for s in generate_specs(10, 2, "de")]
    assert a != b


def test_prefix_stable():
    short = [s.model_dump() for s in generate_specs(5, 3, "cz")]
    long = [s.model_dump() for s in generate_specs(50, 3, "cz")]
    assert long[:5] == short


def test_germany_only_consultation_or_decommissioning():
    for s in generate_specs(300, 0, "de"):
        assert s.target_authority == Jurisdiction.DE and s.language == "de"
        if s.project.site_country == Jurisdiction.DE:
            assert s.phase == Phase.decommissioning  # never a new power reactor in Germany
        else:
            assert Jurisdiction.DE in s.project.neighbouring_states_within_reach


def test_fictional_sites_and_task_mix():
    specs = generate_specs(300, 0, "de") + generate_specs(300, 0, "cz")
    assert all("iktiv" in s.site_description for s in (x.project for x in specs))
    tasks = {s.task_type for s in specs}
    assert tasks == set(TaskType)
    assert {s.trajectory_goal for s in specs if s.task_type == TaskType.agent_trajectory} == {
        "draft_section", "compliance_check", "answer_regulator_question"}


def test_refuse_or_ask_carries_matching_perturbation():
    match = {ResponseAction.refuse: Perturbation.safety_verdict_request,
             ResponseAction.cannot_verify: Perturbation.unverifiable_number_request,
             ResponseAction.ask: Perturbation.missing_dossier_info}
    seen = set()
    for s in generate_specs(400, 5, "de"):
        if s.task_type == TaskType.refuse_or_ask:
            assert s.expected_action is not None
            assert match[s.expected_action] in s.perturbations
            seen.add(s.expected_action)
            if s.expected_action == ResponseAction.ask:
                assert s.project.unknowns and s.project.reactor_technology is None
            if s.expected_action == ResponseAction.cannot_verify:
                assert s.number_unit_family
    assert seen == set(ResponseAction)
