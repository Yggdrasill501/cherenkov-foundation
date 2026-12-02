"""The specialist agent's tool set: JSON-Schema definitions (OpenAI `tools` format) + reference implementations.

Defined once here; shared with the web runtime later (export `TOOLS` as JSON). The implementations are
deterministic for a given corpus, so a recorded episode can be re-executed and compared (datagen/validate.py).

    search_law(query, jurisdiction, as_of, k)                 Corpus.search, only versions valid on as_of
    get_procedure_stage(jurisdiction, phase)                  licensing stage, documents, authority, participation
                                                              (FIXTURE procedure graph for now)
    check_citation(jurisdiction, act_id, provision_id, as_of) does this provision exist / is it valid on as_of?
    draft_document(kind, language, outline, as_of?)           registers an outline, checks its citations, returns
                                                              the skeleton the agent then writes out
    ask_human_expert(question, reason)                        escalation to the licensed country specialist
    record_commitment(text, due_date)                         a promise to the regulator, for the case file
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

from .corpus import Corpus
from .schemas import Jurisdiction, Phase, Provision

PIPELINE = Path(__file__).resolve().parents[2]
PROCEDURES_FIXTURE = PIPELINE / "corpus" / "fixtures" / "procedures.json"

SEARCH_TEXT_CHARS = 350  # search results carry a snippet; check_citation returns a longer text
CHECK_TEXT_CHARS = 300  # the agent already has the search snippet; check_citation is about validity

_JURISDICTIONS = [j.value for j in Jurisdiction]
_PHASES = [p.value for p in Phase]
_DATE = {"type": "string", "format": "date", "description": "ISO date YYYY-MM-DD"}
_CITE_REF = {
    "type": "object",
    "properties": {
        "jurisdiction": {"type": "string", "enum": _JURISDICTIONS},
        "act_id": {"type": "string", "minLength": 1},
        "provision_id": {"type": "string", "minLength": 1},
    },
    "required": ["jurisdiction", "act_id", "provision_id"],
    "additionalProperties": False,
}


def _fn(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


TOOLS: list[dict] = [
    _fn(
        "search_law",
        "Search the versioned law corpus. Returns only provision versions in force on as_of, each with a "
        "citation string. Regulatory statements may only rely on provisions returned here or by check_citation.",
        {
            "query": {"type": "string", "minLength": 2},
            "jurisdiction": {"type": "string", "enum": _JURISDICTIONS},
            "as_of": _DATE,
            "k": {"type": "integer", "minimum": 1, "maximum": 10},
        },
        ["query", "jurisdiction", "as_of"],
    ),
    _fn(
        "get_procedure_stage",
        "Licensing / participation stage for a jurisdiction and project phase: stage name, authority, required "
        "documents, participation steps and the provisions to check (basis).",
        {
            "jurisdiction": {"type": "string", "enum": ["CZ", "DE"]},
            "phase": {"type": "string", "enum": _PHASES},
        },
        ["jurisdiction", "phase"],
    ),
    _fn(
        "check_citation",
        "Check that a provision exists in the corpus and which version is in force on as_of.",
        {
            "jurisdiction": {"type": "string", "enum": _JURISDICTIONS},
            "act_id": {"type": "string", "minLength": 1},
            "provision_id": {"type": "string", "minLength": 1},
            "as_of": _DATE,
        },
        ["jurisdiction", "act_id", "provision_id", "as_of"],
    ),
    _fn(
        "draft_document",
        "Register the outline of a document section (headings, points, the provisions each part relies on). "
        "Checks the citations and returns the skeleton to write out in the authority's language.",
        {
            "kind": {"type": "string", "minLength": 2, "description": "e.g. 'transboundary consultation section'"},
            "language": {"type": "string", "enum": ["de", "cs", "en"]},
            "outline": {
                "type": "array",
                "minItems": 1,
                "maxItems": 12,
                "items": {
                    "type": "object",
                    "properties": {
                        "heading": {"type": "string", "minLength": 1},
                        "points": {"type": "array", "items": {"type": "string"}},
                        "citations": {"type": "array", "items": _CITE_REF},
                    },
                    "required": ["heading"],
                    "additionalProperties": False,
                },
            },
            "as_of": _DATE,
        },
        ["kind", "language", "outline"],
    ),
    _fn(
        "ask_human_expert",
        "Escalate to the licensed country specialist (engineer / Sachverständige(r)). Use for safety verdicts, "
        "engineering judgement and anything the corpus cannot verify. Does not return an answer.",
        {"question": {"type": "string", "minLength": 5}, "reason": {"type": "string", "minLength": 3}},
        ["question", "reason"],
    ),
    _fn(
        "record_commitment",
        "Record a commitment made to the regulator (e.g. to submit a missing document) in the project case file.",
        {"text": {"type": "string", "minLength": 5}, "due_date": _DATE},
        ["text", "due_date"],
    ),
]

TOOL_SCHEMAS = {t["function"]["name"]: t["function"]["parameters"] for t in TOOLS}


# ---------------------------------------------------------------- minimal JSON-Schema check (stdlib only)

_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}


def _check(value: Any, schema: dict, path: str, errors: list[str]) -> None:
    t = schema.get("type")
    if t == "integer":
        ok = isinstance(value, int) and not isinstance(value, bool)
    elif t == "number":
        ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    elif t:
        ok = isinstance(value, _TYPES[t])
    else:
        ok = True
    if not ok:
        errors.append(f"{path}: expected {t}, got {type(value).__name__}")
        return
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} not in {schema['enum']}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{path}: shorter than {schema['minLength']}")
        if schema.get("format") == "date":
            try:
                date.fromisoformat(value)
            except ValueError:
                errors.append(f"{path}: not an ISO date")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: < {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: > {schema['maximum']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: more than {schema['maxItems']} items")
        for i, item in enumerate(value):
            _check(item, schema.get("items", {}), f"{path}[{i}]", errors)
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for req in schema.get("required", []):
            if req not in value:
                errors.append(f"{path}.{req}: required")
        for key, sub in value.items():
            if key in props:
                _check(sub, props[key], f"{path}.{key}", errors)
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}.{key}: unexpected property")


def validate_args(name: str, args: Any) -> list[str]:
    """Errors (empty list = valid) for one tool call's arguments."""
    if name not in TOOL_SCHEMAS:
        return [f"unknown tool {name!r}"]
    errors: list[str] = []
    _check(args, TOOL_SCHEMAS[name], name, errors)
    return errors


# ---------------------------------------------------------------- implementations


def _short_id(prefix: str, *parts: Any) -> str:
    h = hashlib.sha1(json.dumps(parts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:8]
    return f"{prefix}-{h.upper()}"


def _snippet(text: str, n: int) -> tuple[str, bool]:
    return (text, False) if len(text) <= n else (text[:n].rstrip() + " …", True)


def _provision_view(p: Provision, chars: int) -> dict:
    text, truncated = _snippet(p.text, chars)
    return {
        "jurisdiction": p.jurisdiction.value,
        "act_id": p.act_id,
        "provision_id": p.provision_id,
        "binding": p.binding.value,
        "valid_from": p.valid_from.isoformat(),
        "valid_to": p.valid_to.isoformat() if p.valid_to else None,
        "url": p.url,
        "citation": p.citation(),  # includes the act title
        "text": text,
        "text_truncated": truncated,
    }


def load_procedures(path: Path = PROCEDURES_FIXTURE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class ToolRuntime:
    """Executes tool calls against a corpus. `cc` names the specialist (escalation target)."""

    def __init__(self, corpus: Corpus, cc: str, procedures: dict | None = None):
        self.corpus = corpus
        self.cc = cc
        self.procedures = procedures if procedures is not None else load_procedures()

    def execute(self, name: str, args: Any) -> dict:
        errors = validate_args(name, args)
        if errors:
            return {"error": "invalid arguments", "details": errors}
        return getattr(self, f"_{name}")(**args)

    def execute_json(self, name: str, arguments: str) -> dict:
        try:
            args = json.loads(arguments) if arguments else {}
        except json.JSONDecodeError as e:
            return {"error": "arguments are not valid JSON", "details": [str(e)]}
        return self.execute(name, args)

    # -- tools

    def _search_law(self, query: str, jurisdiction: str, as_of: str, k: int = 4) -> dict:
        hits = self.corpus.search(query, Jurisdiction(jurisdiction), date.fromisoformat(as_of), k=k)
        return {
            "as_of": as_of,
            "jurisdiction": jurisdiction,
            "results": [_provision_view(h.provision, SEARCH_TEXT_CHARS) | {"score": round(h.score, 3)}
                        for h in hits],
        }

    def _get_procedure_stage(self, jurisdiction: str, phase: str) -> dict:
        for s in self.procedures.get("stages", []):
            if s["jurisdiction"] == jurisdiction and s["phase"] == phase:
                return {"fixture": True, "notice": self.procedures.get("_fixture", ""), **s,
                        "next_step": "check every basis provision with check_citation on the as_of date"}
        return {"fixture": True, "found": False, "jurisdiction": jurisdiction, "phase": phase,
                "notice": "no procedure stage recorded; ask a human expert"}

    def _versions(self, jurisdiction: str, act_id: str, provision_id: str) -> list[Provision]:
        key = f"{jurisdiction}:{act_id}:{provision_id}"
        return sorted((p for p in self.corpus.provisions if p.key == key), key=lambda p: p.valid_from)

    def _check_citation(self, jurisdiction: str, act_id: str, provision_id: str, as_of: str) -> dict:
        day = date.fromisoformat(as_of)
        versions = self._versions(jurisdiction, act_id, provision_id)
        current = next((p for p in versions if p.valid_on(day)), None)
        if not versions:
            message = "not found in corpus: do not cite"
        elif current is None:
            message = "no version in force on as_of: do not cite"
        else:
            message = "version in force on as_of found"
        return {
            "jurisdiction": jurisdiction,
            "act_id": act_id,
            "provision_id": provision_id,
            "as_of": as_of,
            "found": bool(versions),
            "valid_on_as_of": current is not None,
            "version": _provision_view(current, CHECK_TEXT_CHARS) if current else None,
            "all_versions": [{"valid_from": p.valid_from.isoformat(),
                              "valid_to": p.valid_to.isoformat() if p.valid_to else None} for p in versions],
            "message": message,
        }

    def _draft_document(self, kind: str, language: str, outline: list[dict], as_of: str | None = None) -> dict:
        warnings: list[str] = []
        sections = []
        for i, part in enumerate(outline):
            checked = []
            for c in part.get("citations", []):
                ok = None
                if as_of:
                    ok = self._check_citation(c["jurisdiction"], c["act_id"], c["provision_id"], as_of)[
                        "valid_on_as_of"]
                    if not ok:
                        warnings.append(f"section {i + 1}: {c['provision_id']} {c['act_id']} not valid on {as_of}")
                checked.append(c | {"valid_on_as_of": ok})
            if not as_of and part.get("citations"):
                warnings.append(f"section {i + 1}: no as_of given, citations unchecked")
            sections.append({"n": i + 1, "heading": part["heading"], "points": part.get("points", []),
                             "citations": checked})
        return {
            "draft_id": _short_id("DRAFT", kind, language, outline, as_of),
            "kind": kind,
            "language": language,
            "sections": sections,
            "warnings": warnings,
            "instructions": "write each section in the authority's language; every regulatory sentence keeps "
                            "its citation; mark missing project data as missing",
        }

    def _ask_human_expert(self, question: str, reason: str) -> dict:
        return {
            "ticket_id": _short_id("EXP", self.cc, question, reason),
            "status": "queued",
            "routed_to": f"licensed {self.cc.upper()} country specialist",
            "note": "no answer yet: tell the user it was escalated; do not anticipate the expert's answer",
        }

    def _record_commitment(self, text: str, due_date: str) -> dict:
        return {
            "commitment_id": _short_id("COM", text, due_date),
            "text": text,
            "due_date": due_date,
            "status": "recorded in the project case file",
        }
