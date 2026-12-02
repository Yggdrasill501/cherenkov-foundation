from datetime import date, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from cherenkov.corpus import Corpus
from cherenkov.schemas import (
    Binding,
    Citation,
    ComplianceItem,
    CoverageStatus,
    Jurisdiction,
    Provision,
)

FIXTURES = Path(__file__).resolve().parents[1] / "corpus" / "fixtures"


def test_as_of_picks_version_in_force():
    c = Corpus.load(FIXTURES)
    before = c.search("siting", Jurisdiction.CZ, date(2025, 6, 30))[0].provision
    after = c.search("siting", Jurisdiction.CZ, date(2025, 7, 1))[0].provision
    assert "v1" in before.text and "v2" in after.text


def test_nothing_before_first_version():
    c = Corpus.load(FIXTURES)
    assert c.search("siting", Jurisdiction.CZ, date(2019, 1, 1)) == []


def test_jurisdiction_filter():
    c = Corpus.load(FIXTURES)
    hits = c.search("Öffentlichkeit Sprache", [Jurisdiction.CZ, Jurisdiction.DE], date(2026, 1, 1))
    assert hits and all(h.provision.jurisdiction == Jurisdiction.DE for h in hits)


def _prov(valid_from, valid_to):
    return Provision(
        jurisdiction=Jurisdiction.CZ, source="T", act_id="A", act_title="A", provision_id="§1",
        text="x", language="cs", valid_from=valid_from, valid_to=valid_to, url="u",
        retrieved_at=datetime(2026, 1, 1), binding=Binding.law,
    )


def test_overlapping_versions_rejected():
    with pytest.raises(ValueError, match="overlapping"):
        Corpus([_prov(date(2020, 1, 1), None), _prov(date(2022, 1, 1), None)])


def test_addressed_requires_evidence_and_citation():
    cite = Citation(claim="c", jurisdiction=Jurisdiction.CZ, act_id="A", provision_id="§1",
                    valid_on=date(2026, 1, 1), url="u")
    with pytest.raises(ValidationError):
        ComplianceItem(requirement="r", status=CoverageStatus.addressed, citations=[cite])
    with pytest.raises(ValidationError):
        ComplianceItem(requirement="r", status=CoverageStatus.gap, citations=[])
    ComplianceItem(requirement="r", status=CoverageStatus.gap, citations=[cite])
