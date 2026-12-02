"""Schemas: the single source of truth. Exported to JSON Schema for the web app (`cherenkov export-schemas`)."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator

# ---------------------------------------------------------------- jurisdictions


class Jurisdiction(StrEnum):
    EU = "EU"  # Euratom / EU directives
    INTL = "INTL"  # IAEA, WENRA, Espoo
    CZ = "CZ"
    DE = "DE"


class Binding(StrEnum):
    law = "law"  # act of parliament / directive
    decree = "decree"  # implementing regulation
    guide = "guide"  # regulator guidance
    standard = "standard"  # KTA, IAEA safety standard, WENRA reference level


class Phase(StrEnum):
    siting = "siting"
    eia = "eia"
    construction = "construction"
    commissioning = "commissioning"
    operation = "operation"
    decommissioning = "decommissioning"


# ---------------------------------------------------------------- corpus


class Provision(BaseModel):
    """One versioned paragraph of law or guidance."""

    jurisdiction: Jurisdiction
    source: str = Field(description="Publisher / portal, e.g. 'e-Sbírka', 'gesetze-im-internet.de', 'EUR-Lex'")
    act_id: str = Field(description="e.g. '263/2016 Sb.', 'AtG', '2009/71/Euratom'")
    act_title: str
    provision_id: str = Field(description="e.g. '§ 7 Abs. 1', 'Art. 8a'")
    text: str
    language: str = Field(description="BCP-47, e.g. 'cs', 'de', 'en'")
    valid_from: date
    valid_to: date | None = Field(default=None, description="Exclusive end; None = still in force")
    url: str
    retrieved_at: datetime
    binding: Binding
    phases: list[Phase] = Field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.jurisdiction}:{self.act_id}:{self.provision_id}"

    def valid_on(self, day: date) -> bool:
        return self.valid_from <= day and (self.valid_to is None or day < self.valid_to)

    def citation(self) -> str:
        return f"{self.provision_id} {self.act_id} ({self.act_title}), version valid from {self.valid_from.isoformat()}"


class Citation(BaseModel):
    claim: str = Field(description="The sentence this citation supports")
    jurisdiction: Jurisdiction
    act_id: str
    provision_id: str
    valid_on: date = Field(description="The as_of date the provision was checked against")
    url: str


# ---------------------------------------------------------------- project (the "scene log" of nuclear)


class DossierDocument(BaseModel):
    doc_id: str
    title: str
    kind: str = Field(description="e.g. 'design summary', 'site report', 'PSAR chapter', 'EIA documentation'")


class ProjectFacts(BaseModel):
    """What the dossier says. Extracted, never invented: unknowns go to `unknowns`."""

    project_name: str
    site_country: Jurisdiction
    site_description: str
    phase: Phase
    reactor_technology: str | None = None  # e.g. "PWR SMR"
    thermal_power_mwt: float | None = None
    electric_power_mwe: float | None = None
    units: int | None = None
    cooling: str | None = None
    neighbouring_states_within_reach: list[Jurisdiction] = Field(default_factory=list)
    documents: list[DossierDocument] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------- outputs


class CoverageStatus(StrEnum):
    """Documentation coverage, never a safety verdict (D-004)."""

    addressed = "addressed"
    partial = "partial"
    gap = "gap"
    not_applicable = "not_applicable"
    cannot_verify = "cannot_verify"


class Evidence(BaseModel):
    doc_id: str
    locator: str = Field(description="section / page / paragraph in the dossier")
    quote: str | None = None


class ComplianceItem(BaseModel):
    requirement: str = Field(description="Requirement in plain words, as stated by the cited provision")
    status: CoverageStatus
    evidence: list[Evidence] = Field(default_factory=list)
    citations: list[Citation] = Field(min_length=1)
    open_questions: list[str] = Field(default_factory=list)
    notes: str | None = None

    @model_validator(mode="after")
    def evidence_matches_status(self) -> ComplianceItem:
        if self.status in (CoverageStatus.addressed, CoverageStatus.partial) and not self.evidence:
            raise ValueError(f"status '{self.status}' needs at least one evidence pointer")
        return self


class AdapterTraceEntry(BaseModel):
    part: str  # e.g. "items[3]", "draft:DE:section-2"
    adapter: str  # e.g. "base", "cz", "de"
    model: str


class ComplianceMatrix(BaseModel):
    project: ProjectFacts
    jurisdiction: Jurisdiction
    as_of: date
    items: list[ComplianceItem]
    missing_info: list[str] = Field(default_factory=list)
    adapter_trace: list[AdapterTraceEntry] = Field(default_factory=list)


class DraftParagraph(BaseModel):
    text: str
    citations: list[Citation] = Field(default_factory=list)


class DraftSection(BaseModel):
    target_authority: Jurisdiction
    language: str
    purpose: str = Field(description="e.g. 'Espoo transboundary consultation: project description'")
    heading: str
    paragraphs: list[DraftParagraph]
    adapter: str


EXPORTED = [Provision, Citation, ProjectFacts, ComplianceItem, ComplianceMatrix, DraftSection]
