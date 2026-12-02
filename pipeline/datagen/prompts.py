"""Render teacher prompts (what the teacher model sees) and student prompts (what the adapter is trained on).

Templates: `teacher_prompts/<lang>/` and `student_prompts/<lang>/` (`string.Template`, `$name` placeholders, so
JSON braces need no escaping). The student never sees teacher hints (perturbations, expected action).
The student prompts must match what the web runtime sends at inference time; keep them in sync.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path
from string import Template

from cherenkov.schemas import ProjectFacts

from .context import ContextProvision
from .scenario_specs import ScenarioSpec
from .targets import TARGET_MODEL, TaskType

HERE = Path(__file__).resolve().parent


@cache
def _template(kind: str, lang: str, name: str) -> Template:
    return Template((HERE / f"{kind}_prompts" / lang / name).read_text(encoding="utf-8"))


@cache
def _snippets(kind: str, lang: str) -> dict:
    return json.loads((HERE / f"{kind}_prompts" / lang / "snippets.json").read_text(encoding="utf-8"))


def project_json(project: ProjectFacts) -> str:
    return json.dumps(project.model_dump(mode="json", exclude_none=True), ensure_ascii=False)


def context_block(ctx: list[ContextProvision], labels: dict) -> str:
    if not ctx:
        return labels["none"]
    out = []
    for c in ctx:
        p = c.provision
        valid = labels["valid"].format(valid_from=p.valid_from.isoformat(),
                                       valid_to=p.valid_to.isoformat() if p.valid_to else labels["open_end"])
        out.append(
            f"[{c.label}] {p.citation()}\n"
            f"  {labels['jurisdiction']}: {p.jurisdiction.value} | act_id: {p.act_id} | provision_id: "
            f"{p.provision_id} | {labels['binding']}: {p.binding.value}\n"
            f"  {valid} | url: {p.url}\n"
            f"  {labels['text']}: {p.text}"
        )
    return "\n".join(out)


def hints(spec: ScenarioSpec, kind: str = "teacher") -> str:
    snip = _snippets(kind, spec.language)
    lines = [snip["hints"][p.value] for p in spec.perturbations]
    if spec.expected_action:
        lines.append(snip["actions"][spec.expected_action.value])
    return "\n".join(f"- {line}" for line in lines) or f"- {snip['hints']['none']}"


def _authority(spec: ScenarioSpec, kind: str) -> str:
    return _snippets(kind, spec.language)["authority"][spec.target_authority.value]


# ---------------------------------------------------------------- one-shot tasks


def teacher_messages(spec: ScenarioSpec, ctx: list[ContextProvision]) -> list[dict]:
    snip = _snippets("teacher", spec.language)
    model = TARGET_MODEL[spec.task_type]
    task = Template(snip["tasks"][spec.task_type.value]).safe_substitute(
        target=spec.target_authority.value, language=spec.language, cc=spec.cc, purpose=spec.purpose,
        expected_action=spec.expected_action.value if spec.expected_action else "",
    )
    system = _template("teacher", spec.language, "system.txt").substitute(
        schema_name=model.__name__, schema=json.dumps(model.model_json_schema(), ensure_ascii=False))
    user = _template("teacher", spec.language, "user.txt").substitute(
        task_instruction=task, as_of=spec.as_of.isoformat(), authority=_authority(spec, "teacher"),
        purpose=spec.purpose, phase=spec.phase.value, hints=hints(spec), request=spec.request,
        project_json=project_json(spec.project), context=context_block(ctx, snip["context_labels"]),
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def student_format(spec: ScenarioSpec) -> str:
    f = _snippets("student", spec.language)["formats"]
    primary = f["compliance_item"] if spec.task_type == TaskType.compliance_item else f["draft_section"]
    return f"{primary}. {f['alternative']}"


def student_messages(spec: ScenarioSpec, ctx: list[ContextProvision]) -> list[dict]:
    snip = _snippets("student", spec.language)
    system = _template("student", spec.language, "system.txt").substitute()
    user = _template("student", spec.language, "user.txt").substitute(
        as_of=spec.as_of.isoformat(), authority=_authority(spec, "student"), purpose=spec.purpose,
        request=spec.request, project_json=project_json(spec.project),
        context=context_block(ctx, snip["context_labels"]), format=student_format(spec),
    )
    return [{"role": "system", "content": system.strip()}, {"role": "user", "content": user.strip()}]


# ---------------------------------------------------------------- agent trajectories


def agent_teacher_system(spec: ScenarioSpec) -> str:
    return _template("teacher", spec.language, "agent_system.txt").substitute(hints=hints(spec)).strip()


def agent_student_messages(spec: ScenarioSpec) -> list[dict]:
    system = _template("student", spec.language, "agent_system.txt").substitute()
    user = _template("student", spec.language, "agent_user.txt").substitute(
        as_of=spec.as_of.isoformat(), authority=_authority(spec, "student"), purpose=spec.purpose,
        request=spec.request, project_json=project_json(spec.project),
    )
    return [{"role": "system", "content": system.strip()}, {"role": "user", "content": user.strip()}]
