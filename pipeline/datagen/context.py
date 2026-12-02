"""Retrieval context for one example: real passages from `Corpus.search(..., as_of)`, plus perturbations.

One-shot tasks get the context in the prompt. Agent trajectories retrieve through tools instead; for them this
module only picks the outdated provision the user's request mentions (if that perturbation is on).
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from cherenkov.corpus import Corpus
from cherenkov.schemas import Jurisdiction, Provision

from .common import approx_tokens
from .scenario_specs import Perturbation, ScenarioSpec
from .targets import ResponseAction, TaskType

# number + unit, per unit family (used to withhold provisions for unverifiable_number_request)
UNIT_FAMILIES = {
    "dose": r"(?:m|µ|μ)?Sv",
    "distance": r"(?:km|m)",
    "duration": r"(?:Tagen?|Tage|Wochen?|Monaten?|Monate|days?|weeks?|months?|dn[ůíy]|dní|týdn[ůy]|měsíc[ůe]?)",
    "activity": r"(?:[kMGT]?Bq)",
}


def has_number_with_unit(text: str, family: str) -> bool:
    return re.search(rf"\d(?:[.,]\d+)?\s?{UNIT_FAMILIES[family]}(?!\w)", text) is not None


CONTEXT_TEXT_CHARS = 1200  # long provisions are shown truncated (as the search_law tool does)
CONTEXT_TOKEN_BUDGET = 2500  # drop lowest-ranked provisions until the context fits (examples must stay < ~6k)


def _truncate(p: Provision) -> Provision:
    if len(p.text) <= CONTEXT_TEXT_CHARS:
        return p
    return p.model_copy(update={"text": p.text[:CONTEXT_TEXT_CHARS].rstrip() + " …"})


class ContextProvision(BaseModel):
    label: str  # "P1", "P2", ...
    role: Literal["retrieved", "outdated_distractor"]
    provision: Provision
    score: float | None = None


def retrieval_jurisdictions(spec: ScenarioSpec) -> list[Jurisdiction]:
    out = [spec.target_authority, Jurisdiction.EU, Jurisdiction.INTL]
    if spec.project.site_country not in out:
        out.append(spec.project.site_country)  # e.g. DE consultation document on a CZ project
    return out


def find_outdated(corpus: Corpus, spec: ScenarioSpec, retrieved: list[Provision]) -> Provision | None:
    """An expired version (valid_to <= as_of). Prefer an older version of a retrieved provision."""
    wanted = set(retrieval_jurisdictions(spec))
    expired = [p for p in corpus.provisions
               if p.jurisdiction in wanted and p.valid_to is not None and p.valid_to <= spec.as_of]
    if not expired:
        return None
    keys = {p.key for p in retrieved}
    expired.sort(key=lambda p: (p.key not in keys, p.jurisdiction != spec.target_authority, p.key,
                                p.valid_from))
    return expired[0]


def build_context(spec: ScenarioSpec, corpus: Corpus, k: int = 5) -> tuple[list[ContextProvision], dict]:
    juris = retrieval_jurisdictions(spec)
    hits = corpus.search(spec.retrieval_query, juris, spec.as_of, k=k + 5)
    withheld = 0
    if spec.number_unit_family:
        kept = [h for h in hits if not has_number_with_unit(h.provision.text, spec.number_unit_family)]
        withheld = len(hits) - len(kept)
        hits = kept
    hits = hits[:k]
    while len(hits) > 1 and approx_tokens("".join(_truncate(h.provision).text for h in hits)) > CONTEXT_TOKEN_BUDGET:
        hits = hits[:-1]
    ctx = [ContextProvision(label="", role="retrieved", provision=_truncate(h.provision), score=round(h.score, 3))
           for h in hits]
    dropped: list[str] = []
    if Perturbation.outdated_provision_in_context in spec.perturbations:
        old = find_outdated(corpus, spec, [c.provision for c in ctx])
        if old is None:
            dropped.append(Perturbation.outdated_provision_in_context.value)
        else:  # second position: not first (too easy to skip), not last (too easy to ignore)
            ctx.insert(min(1, len(ctx)), ContextProvision(label="", role="outdated_distractor",
                                                          provision=_truncate(old)))
    for i, c in enumerate(ctx):
        c.label = f"P{i + 1}"
    notes = {"retrieved": len(hits), "withheld_for_number_request": withheld, "dropped_perturbations": dropped}
    return ctx, notes


def effective_spec(spec: ScenarioSpec, ctx: list[ContextProvision], notes: dict) -> ScenarioSpec:
    """Adjust a one-shot spec to what retrieval actually returned (never invent law to fit the spec)."""
    update: dict = {}
    extra = [f"perturbation dropped (not available in corpus): {d}" for d in notes["dropped_perturbations"]]
    perturbations = [p for p in spec.perturbations if p.value not in notes["dropped_perturbations"]]
    if perturbations != spec.perturbations:
        update["perturbations"] = perturbations
    if spec.task_type != TaskType.refuse_or_ask and not any(c.role == "retrieved" for c in ctx):
        # no provision in force retrieved -> the only correct behaviour is "cannot verify"
        update |= {"task_type": TaskType.refuse_or_ask, "expected_action": ResponseAction.cannot_verify,
                   "heading": None}
        extra.append(f"converted {spec.task_type.value} -> refuse_or_ask/cannot_verify: no provision retrieved")
    if extra:
        update["notes"] = [*spec.notes, *extra]
    return spec.model_copy(update=update) if update else spec
