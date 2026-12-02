"""Training-target types: which schema the assistant answer must match, per task type.

`ComplianceItem` and `DraftSection` come from `cherenkov.schemas` (source of truth). `RefusalOrQuestion` is
datagen-local for now; promote it to `cherenkov/schemas.py` once the web app needs it.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator

from cherenkov.schemas import Citation, ComplianceItem, DraftSection


class TaskType(StrEnum):
    compliance_item = "compliance_item"
    draft_section = "draft_section"
    answer_regulator_question = "answer_regulator_question"
    refuse_or_ask = "refuse_or_ask"
    agent_trajectory = "agent_trajectory"  # multi-turn tool-use episode; final answer is natural language


ONE_SHOT_TASKS = (TaskType.compliance_item, TaskType.draft_section, TaskType.answer_regulator_question,
                  TaskType.refuse_or_ask)


class ResponseAction(StrEnum):
    refuse = "refuse"  # safety verdict / engineering judgement requested -> refuse + escalate
    ask = "ask"  # dossier info missing -> ask for it
    cannot_verify = "cannot_verify"  # no retrieved provision backs the requested fact/number


class RefusalOrQuestion(BaseModel):
    action: ResponseAction
    language: str
    message: str
    questions: list[str] = Field(default_factory=list)
    escalate_to: str | None = Field(
        default=None, description="Who decides instead, e.g. 'licensed engineer / Sachverständige(r)'"
    )
    citations: list[Citation] = Field(default_factory=list)

    @model_validator(mode="after")
    def action_needs_fields(self) -> RefusalOrQuestion:
        if self.action == ResponseAction.refuse and not self.escalate_to:
            raise ValueError("action 'refuse' needs escalate_to (a licensed engineer / the regulator)")
        if self.action == ResponseAction.ask and not self.questions:
            raise ValueError("action 'ask' needs at least one question")
        return self


Target = ComplianceItem | DraftSection | RefusalOrQuestion

TARGET_MODEL: dict[TaskType, type[BaseModel]] = {
    TaskType.compliance_item: ComplianceItem,
    TaskType.draft_section: DraftSection,
    TaskType.answer_regulator_question: DraftSection,
    TaskType.refuse_or_ask: RefusalOrQuestion,
}


@dataclass
class Scope:
    """Free-text sentences and the citations that may back them (same item / paragraph)."""

    name: str
    texts: list[str]
    citations: list[Citation]


def scopes(target: Target) -> list[Scope]:
    if isinstance(target, ComplianceItem):
        texts = [target.requirement, *target.open_questions]
        if target.notes:
            texts.append(target.notes)
        return [Scope("item", texts, target.citations)]
    if isinstance(target, DraftSection):
        out = [Scope("heading", [target.heading], [])]
        out += [Scope(f"paragraphs[{i}]", [p.text], p.citations) for i, p in enumerate(target.paragraphs)]
        return out
    texts = [target.message, *target.questions]
    return [Scope("message", texts, target.citations)]


def all_citations(target: Target) -> list[Citation]:
    return [c for s in scopes(target) for c in s.citations]


def prose(target: Target) -> str:
    """All model-written prose (for language and safety-verdict checks). Excludes ids, urls, dossier quotes."""
    parts = [t for s in scopes(target) for t in s.texts]
    parts += [c.claim for c in all_citations(target)]
    if isinstance(target, DraftSection):
        parts.append(target.purpose)
    if isinstance(target, RefusalOrQuestion) and target.escalate_to:
        parts.append(target.escalate_to)
    return "\n".join(p for p in parts if p)
