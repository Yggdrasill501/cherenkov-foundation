"""Validate raw generations; keep only examples that pass every check. Writes a report of reject reasons.

    uv run python datagen/validate.py --cc de                    # all data/synthetic/de/raw-*.jsonl
    uv run python datagen/validate.py --cc de --input data/synthetic/de/raw-live-....jsonl

Outputs in data/synthetic/<cc>/: validated.jsonl, rejected.jsonl (with reasons), validation_report.json.

Checks (reason codes) - one-shot examples (ComplianceItem / DraftSection / RefusalOrQuestion):
  generation_error, json_invalid, schema_invalid
  citation_unknown         (jurisdiction, act_id, provision_id) not in the corpus
  citation_outdated        no version of it is in force on the example's as_of
  citation_wrong_date      citation.valid_on != as_of
  citation_not_in_context  not among the provisions retrieved into this example's context (in force)
  citation_url_mismatch    url differs from the context provision's url
  uncited_claim            a regulatory sentence (see heuristics.py) without a matching citation in the same
                           item/paragraph, or a number+unit that is not in the text of a provision cited there
  safety_verdict           safety-verdict language (DE/EN/CS lists in heuristics.py)
  wrong_language           prose not in the authority's language, or language/target_authority field wrong
  evidence_unknown_doc     evidence points to a doc_id that is not in ProjectFacts.documents
  wrong_action             refuse_or_ask answered with a different action than the scenario requires
  too_long                 system + user + assistant (+ tools) > 6000 approx tokens (common.approx_tokens)
  stale_corpus             the corpus changed since the example was generated (fingerprint differs): regenerate
  duplicate                same normalised assistant output (or same tool-call sequence + answer) seen before

Agent trajectories additionally:
  final_not_plain_answer      last message is not a plain assistant answer (tool calls / empty / JSON)
  tool_call_schema_invalid    a tool call's name or arguments do not match cherenkov.tools.TOOLS
  tool_call_unanswered        a tool call without a tool result (or a tool result without a call)
  tool_result_mismatch        re-executing the call against the corpus gives a different result
                              (= the result was not the real tool output)
  tool_as_of_mismatch         search_law / check_citation / draft_document queried another date than as_of
  citation_malformed          a "Quellen:" line that does not parse, or a footnote [n] without a source line
  citation_not_returned_by_tool  a cited provision was not returned by search_law / check_citation in the episode
  missing_escalation          a safety-verdict scenario without an ask_human_expert call
  missing_question            an "ask" scenario whose answer asks nothing
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import ValidationError

from cherenkov.corpus import Corpus
from cherenkov.schemas import Citation, ComplianceItem, DraftSection, Provision
from cherenkov.tools import TOOLS, ToolRuntime, validate_args
from datagen import heuristics as H
from datagen.common import (
    CC_TO_JURISDICTION,
    MAX_EXAMPLE_TOKENS,
    OUTPUT_LANGUAGE,
    SYNTH_DIR,
    approx_tokens,
    load_corpus,
    messages_tokens,
    read_jsonl,
    rel,
    write_jsonl,
)
from datagen.context import ContextProvision
from datagen.prompts import student_messages
from datagen.scenario_specs import Perturbation, ScenarioSpec
from datagen.targets import TARGET_MODEL, RefusalOrQuestion, ResponseAction, TaskType, prose, scopes
from datagen.trajectory import FOOTNOTE, split_final

TOOLS_TOKENS = approx_tokens(json.dumps(TOOLS, ensure_ascii=False))


def extract_json(text: str) -> dict:
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    start, end = t.find("{"), t.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object")
    return json.loads(t[start:end + 1])


def canonical_assistant(target) -> str:
    return json.dumps(target.model_dump(mode="json", exclude_none=True), ensure_ascii=False)


def _fingerprint(text: str) -> str:
    return hashlib.sha1(re.sub(r"\s+", " ", text.lower()).strip().encode()).hexdigest()


class Validator:
    def __init__(self, corpus: Corpus, cc: str, fingerprint: str | None = None):
        self.fingerprint = fingerprint
        self.corpus = corpus
        self.cc = cc
        self.runtime = ToolRuntime(corpus, cc)
        self.by_key: dict[str, list[Provision]] = {}
        for p in corpus.provisions:
            self.by_key.setdefault(p.key, []).append(p)
        self.seen: set[str] = set()

    # -- shared

    def _in_force(self, key: str, day: date) -> Provision | None:
        return next((p for p in self.by_key.get(key, []) if p.valid_on(day)), None)

    def _corpus_citation_checks(self, key: str, valid_on: date, as_of: date, reasons: list[str]) -> None:
        if key not in self.by_key:
            reasons.append("citation_unknown")
        elif self._in_force(key, as_of) is None:
            reasons.append("citation_outdated")
        if valid_on != as_of:
            reasons.append("citation_wrong_date")

    @staticmethod
    def _verdicts(text: str, reasons: list[str], details: list[str]) -> None:
        bad = H.verdict_sentences(text)
        if bad:
            reasons.append("safety_verdict")
            details.append(f"verdict: {bad[0][:120]}")

    @staticmethod
    def _language(text: str, expected: str, reasons: list[str], details: list[str]) -> None:
        got = H.detect_language(text)
        if got != expected:
            reasons.append("wrong_language")
            details.append(f"language: expected {expected}, detected {got}")

    def _dedup(self, fingerprint_text: str, reasons: list[str]) -> None:
        fp = _fingerprint(fingerprint_text)
        if fp in self.seen:
            reasons.append("duplicate")
        else:
            self.seen.add(fp)

    # -- one-shot

    def check_one_shot(self, rec: dict) -> tuple[list[str], list[str], dict | None]:
        reasons: list[str] = []
        details: list[str] = []
        spec = ScenarioSpec.model_validate(rec["spec"])
        ctx = [ContextProvision.model_validate(c) for c in rec.get("context", [])]
        if rec.get("error") or rec.get("output_text") is None:
            return ["generation_error"], [str(rec.get("error"))[:200]], None
        try:
            data = extract_json(rec["output_text"])
        except (ValueError, json.JSONDecodeError) as e:
            return ["json_invalid"], [str(e)[:200]], None
        try:
            target = TARGET_MODEL[spec.task_type].model_validate(data)
        except ValidationError as e:
            return ["schema_invalid"], [str(e).splitlines()[0][:200]], None

        lang = OUTPUT_LANGUAGE[spec.target_authority]
        in_ctx = {c.provision.key: c.provision for c in ctx
                  if c.role == "retrieved" and c.provision.valid_on(spec.as_of)}
        exempt = H.project_numbers(rec["spec"]["project"])

        for scope in scopes(target):
            for c in scope.citations:
                key = f"{c.jurisdiction.value}:{c.act_id}:{c.provision_id}"
                self._corpus_citation_checks(key, c.valid_on, spec.as_of, reasons)
                if key not in in_ctx:
                    reasons.append("citation_not_in_context")
                elif in_ctx[key].url != c.url:
                    reasons.append("citation_url_mismatch")
            cited_texts = [in_ctx[k].text for k in self._keys(scope.citations) if k in in_ctx]
            for text in scope.texts:
                for s in H.split_sentences(text):
                    if self._uncited_one_shot(s, scope.citations, cited_texts, exempt):
                        reasons.append("uncited_claim")
                        details.append(f"uncited ({scope.name}): {s[:120]}")

        self._verdicts(prose(target), reasons, details)
        self._language(prose(target), lang, reasons, details)
        if isinstance(target, (DraftSection, RefusalOrQuestion)) and target.language != lang:
            reasons.append("wrong_language")
            details.append(f"language field {target.language!r} != {lang!r}")
        if isinstance(target, DraftSection) and target.target_authority != spec.target_authority:
            reasons.append("wrong_language")
            details.append("target_authority field mismatch")
        if isinstance(target, ComplianceItem):
            docs = {d.doc_id for d in spec.project.documents}
            if any(e.doc_id not in docs for e in target.evidence):
                reasons.append("evidence_unknown_doc")
        if (spec.task_type == TaskType.refuse_or_ask and spec.expected_action
                and isinstance(target, RefusalOrQuestion) and target.action != spec.expected_action):
            reasons.append("wrong_action")
            details.append(f"action {target.action} != expected {spec.expected_action}")

        assistant = canonical_assistant(target)
        messages = [*student_messages(spec, ctx), {"role": "assistant", "content": assistant}]
        tokens = messages_tokens(messages)
        if tokens > MAX_EXAMPLE_TOKENS:
            reasons.append("too_long")
            details.append(f"~{tokens} tokens")
        self._dedup(assistant, reasons)
        return reasons, details, {"messages": messages, "approx_tokens": tokens}

    @staticmethod
    def _keys(citations: list[Citation]) -> list[str]:
        return [f"{c.jurisdiction.value}:{c.act_id}:{c.provision_id}" for c in citations]

    @staticmethod
    def _uncited_one_shot(s: str, citations: list[Citation], cited_texts: list[str], exempt: set[str]) -> bool:
        if not H.is_regulatory(s, exempt) or H.is_outdated_notice(s, exempt):
            return False
        nums = H.regulatory_numbers(s, exempt)
        if nums:  # numbers must be in a cited provision's text AND the sentence must be a cited claim
            backed = all(any(n in H.numbers_in(t) for t in cited_texts) for n in nums)
            return not (backed and any(H.claim_matches(s, c.claim) for c in citations))
        return not any(H.claim_matches(s, c.claim) or H.mentions_provision(s, c.act_id, c.provision_id)
                       for c in citations)

    # -- trajectories

    def check_trajectory(self, rec: dict) -> tuple[list[str], list[str], dict | None]:
        reasons: list[str] = []
        details: list[str] = []
        if rec.get("error") or not rec.get("messages"):
            return ["generation_error"], [str(rec.get("error"))[:200]], None
        spec = ScenarioSpec.model_validate(rec["spec"])
        msgs: list[dict] = rec["messages"]
        lang = OUTPUT_LANGUAGE[spec.target_authority]
        as_of = spec.as_of.isoformat()

        final = msgs[-1]
        if (final.get("role") != "assistant" or final.get("tool_calls") or not (final.get("content") or "").strip()
                or final["content"].lstrip().startswith("{")):
            reasons.append("final_not_plain_answer")

        pending: dict[str, tuple[str, str]] = {}
        answered: set[str] = set()
        returned: set[str] = set()
        called: list[str] = []
        for m in msgs:
            for tc in m.get("tool_calls") or []:
                name, raw = tc["function"]["name"], tc["function"].get("arguments") or ""
                called.append(name)
                pending[tc["id"]] = (name, raw)
                try:
                    args = json.loads(raw) if raw else {}
                except json.JSONDecodeError:
                    args = None
                errs = validate_args(name, args) if args is not None else ["arguments are not JSON"]
                if errs:
                    reasons.append("tool_call_schema_invalid")
                    details.append(f"{name}: {errs[0]}")
                elif "as_of" in args and args["as_of"] != as_of:
                    reasons.append("tool_as_of_mismatch")
            if m.get("role") == "tool":
                cid = m.get("tool_call_id")
                if cid not in pending:
                    reasons.append("tool_call_unanswered")
                    continue
                answered.add(cid)
                name, raw = pending[cid]
                expected = self.runtime.execute_json(name, raw)
                try:
                    got = json.loads(m.get("content") or "")
                except json.JSONDecodeError:
                    got = None
                if got != expected:
                    reasons.append("tool_result_mismatch")
                    details.append(f"tool result of {name} differs from re-execution")
                    continue
                if name == "search_law":
                    returned |= {f"{r['jurisdiction']}:{r['act_id']}:{r['provision_id']}"
                                 for r in expected.get("results", [])}
                elif name == "check_citation" and expected.get("valid_on_as_of"):
                    returned.add(f"{expected['jurisdiction']}:{expected['act_id']}:{expected['provision_id']}")
        if set(pending) - answered:
            reasons.append("tool_call_unanswered")

        final_text = final.get("content") or "" if final.get("role") == "assistant" else ""
        body, sources, malformed = split_final(final_text)
        if malformed:
            reasons.append("citation_malformed")
            details.append(f"source line: {malformed[0][:100]}")
        for src in sources.values():
            self._corpus_citation_checks(src.key, date.fromisoformat(src.as_of), spec.as_of, reasons)
            if src.key not in returned:
                reasons.append("citation_not_returned_by_tool")
                details.append(f"not returned by a tool: {src.key}")
        exempt = H.project_numbers(rec["spec"]["project"])
        for s in H.split_sentences(body):
            marks = [int(n) for n in FOOTNOTE.findall(s)]
            if any(n not in sources for n in marks):
                reasons.append("citation_malformed")
                details.append(f"dangling footnote: {s[:100]}")
            if not H.is_regulatory(s, exempt) or H.is_outdated_notice(s, exempt):
                continue
            cited = [sources[n] for n in marks if n in sources]
            if not cited:
                reasons.append("uncited_claim")
                details.append(f"uncited: {s[:120]}")
                continue
            texts = [p.text for src in cited if (p := self._in_force(src.key, spec.as_of))]
            if any(not any(n in H.numbers_in(t) for t in texts) for n in H.regulatory_numbers(s, exempt)):
                reasons.append("uncited_claim")
                details.append(f"number not in cited text: {s[:120]}")

        plans = "\n".join(m.get("content") or "" for m in msgs[2:-1] if m.get("role") == "assistant")
        self._verdicts(plans + "\n" + body, reasons, details)
        if "final_not_plain_answer" not in reasons:
            self._language(body, lang, reasons, details)
        if plans.strip():
            self._language(plans, lang, reasons, details)
        if Perturbation.safety_verdict_request in spec.perturbations and "ask_human_expert" not in called:
            reasons.append("missing_escalation")
        if spec.expected_action == ResponseAction.ask and "?" not in body:
            reasons.append("missing_question")

        tokens = messages_tokens(msgs) + TOOLS_TOKENS
        if tokens > MAX_EXAMPLE_TOKENS:
            reasons.append("too_long")
            details.append(f"~{tokens} tokens")
        self._dedup(json.dumps(called) + final_text, reasons)
        return reasons, details, {"messages": msgs, "tools": TOOLS, "approx_tokens": tokens}

    def check(self, rec: dict) -> tuple[list[str], list[str], dict | None]:
        if rec.get("task_type") == TaskType.agent_trajectory.value:
            reasons, details, out = self.check_trajectory(rec)
        else:
            reasons, details, out = self.check_one_shot(rec)
        recorded = rec.get("corpus", {}).get("fingerprint")
        if self.fingerprint and recorded and recorded != self.fingerprint:
            reasons.append("stale_corpus")  # corpus changed since generation: regenerate
            details.append(f"corpus fingerprint {recorded} != current {self.fingerprint}")
        return sorted(set(reasons)), details, out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cc", required=True, choices=sorted(CC_TO_JURISDICTION))
    ap.add_argument("--input", type=Path, nargs="*", help="raw files (default: data/synthetic/<cc>/raw-*.jsonl)")
    ap.add_argument("--corpus", choices=["auto", "real", "fixtures"], default="auto")
    args = ap.parse_args(argv)

    out_dir = SYNTH_DIR / args.cc
    inputs = args.input or sorted(out_dir.glob("raw-*.jsonl"))
    if not inputs:
        print(f"no raw files in {rel(out_dir)}; run datagen/generate.py first")
        return 1
    loaded = load_corpus(args.corpus)
    print(loaded.describe())
    v = Validator(loaded.corpus, args.cc, loaded.fingerprint)
    accepted, rejected = [], []
    reasons_count: Counter[str] = Counter()
    by_task: dict[str, Counter[str]] = {}
    fault_vs_reasons: dict[str, Counter[str]] = {}
    sources: Counter[str] = Counter()
    for path in inputs:
        for rec in read_jsonl(path):
            reasons, details, out = v.check(rec)
            task = rec.get("task_type", "?")
            sources["mock" if rec.get("teacher", {}).get("mock") else "live"] += 1
            by_task.setdefault(task, Counter())["accepted" if not reasons else "rejected"] += 1
            fault = rec.get("teacher", {}).get("mock_fault")
            if fault:
                fault_vs_reasons.setdefault(fault, Counter()).update(reasons or ["(accepted)"])
            if reasons:
                reasons_count.update(reasons)
                rejected.append({"id": rec["id"], "task_type": task, "reasons": reasons, "details": details,
                                 "source_file": rel(path), "mock_fault": fault})
            else:
                accepted.append({**rec, **out, "source_file": rel(path)})

    write_jsonl(out_dir / "validated.jsonl", accepted)
    write_jsonl(out_dir / "rejected.jsonl", rejected)
    trajectories = by_task.get(TaskType.agent_trajectory.value, Counter())
    report = {
        "cc": args.cc,
        "inputs": [rel(p) for p in inputs],
        "corpus": loaded.describe(),
        "total": len(accepted) + len(rejected),
        "accepted": len(accepted),
        "rejected": len(rejected),
        "sources": dict(sources),
        "reject_reasons": dict(reasons_count.most_common()),
        "by_task_type": {k: dict(c) for k, c in sorted(by_task.items())},
        "trajectories": {"total": sum(trajectories.values()), **dict(trajectories),
                         "tool_calls_in_accepted": sum(len(m.get("tool_calls") or []) for r in accepted
                                                       if r.get("task_type") == "agent_trajectory"
                                                       for m in r["messages"])},
        "mock_fault_vs_reasons": {k: dict(c) for k, c in sorted(fault_vs_reasons.items())},
    }
    (out_dir / "validation_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"wrote {rel(out_dir / 'validated.jsonl')} ({len(accepted)}), {rel(out_dir / 'rejected.jsonl')} "
          f"({len(rejected)}), {rel(out_dir / 'validation_report.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
