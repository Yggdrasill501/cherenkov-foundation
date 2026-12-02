"""Agent trajectories: multi-turn tool-use episodes of a CZ / DE specialist agent.

The teacher (live model or deterministic mock) only CHOOSES the next message and its tool calls; `run_episode`
executes every call with the real tool implementations (`cherenkov.tools.ToolRuntime`) against the corpus and
appends the real result. The teacher never writes a tool result.

Final answer convention (plain natural language, parsed by the validator):

    ... body text, every regulatory sentence carries a footnote mark [1] ...

    Quellen:                                   (cs: "Zdroje:")
    [1] DE · FIX-DE · § 1 · Stand 2026-03-01 · https://...      (cs: "stav k")
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Protocol

from cherenkov.corpus import Corpus
from cherenkov.tools import TOOLS, ToolRuntime

from .mock_teacher import P, docs_sentence, project_sentence
from .prompts import agent_student_messages, agent_teacher_system
from .scenario_specs import QUERY_TERMS, Perturbation, ScenarioSpec
from .targets import ResponseAction

MAX_STEPS = 8

# ---------------------------------------------------------------- final answer format

SOURCES_HEADERS = ("Quellen:", "Zdroje:", "Sources:")
SOURCE_LINE = re.compile(
    r"^\s*\[(\d+)\]\s*(DE|CZ|EU|INTL)\s*·\s*(.+?)\s*·\s*(.+?)\s*·\s*(?:Stand|stav k|as of)\s*"
    r"(\d{4}-\d{2}-\d{2})(?:\s*·\s*(\S+))?\s*$"
)
FOOTNOTE = re.compile(r"\[(\d+)\]")


@dataclass(frozen=True)
class Source:
    n: int
    jurisdiction: str
    act_id: str
    provision_id: str
    as_of: str
    url: str | None

    @property
    def key(self) -> str:
        return f"{self.jurisdiction}:{self.act_id}:{self.provision_id}"


def split_final(text: str) -> tuple[str, dict[int, Source], list[str]]:
    """(body, sources by footnote number, malformed source lines)."""
    lines = text.splitlines()
    idx = next((i for i, line in enumerate(lines) if line.strip() in SOURCES_HEADERS), None)
    if idx is None:
        return text, {}, []
    sources: dict[int, Source] = {}
    malformed: list[str] = []
    for line in lines[idx + 1:]:
        if not line.strip():
            continue
        m = SOURCE_LINE.match(line)
        if not m:
            malformed.append(line.strip())
            continue
        n = int(m.group(1))
        sources[n] = Source(n, m.group(2), m.group(3), m.group(4), m.group(5), m.group(6))
    return "\n".join(lines[:idx]), sources, malformed


def source_line(n: int, view: dict, as_of: date, lang: str) -> str:
    return (f"[{n}] {view['jurisdiction']} · {view['act_id']} · {view['provision_id']} · "
            f"{P[lang]['stand']} {as_of.isoformat()} · {view['url']}")


# ---------------------------------------------------------------- episode runner


class Policy(Protocol):
    def next_message(self, messages: list[dict]) -> dict: ...


def run_episode(spec: ScenarioSpec, runtime: ToolRuntime, policy: Policy, max_steps: int = MAX_STEPS
                ) -> tuple[list[dict], str]:
    messages = agent_student_messages(spec)
    for _ in range(max_steps):
        msg = policy.next_message(messages)
        messages.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            return messages, "final"
        for tc in calls:
            result = runtime.execute_json(tc["function"]["name"], tc["function"].get("arguments") or "")
            messages.append({"role": "tool", "tool_call_id": tc["id"],
                             "content": json.dumps(result, ensure_ascii=False)})
    return messages, "max_steps"


def tool_exchanges(messages: list[dict]) -> list[tuple[str, str, dict | None]]:
    """(tool name, raw arguments, parsed result) in episode order."""
    calls: dict[str, tuple[str, str]] = {}
    out = []
    for m in messages:
        for tc in m.get("tool_calls") or []:
            calls[tc["id"]] = (tc["function"]["name"], tc["function"].get("arguments") or "")
        if m.get("role") == "tool" and m.get("tool_call_id") in calls:
            name, args = calls[m["tool_call_id"]]
            try:
                result = json.loads(m["content"])
            except (json.JSONDecodeError, TypeError):
                result = None
            out.append((name, args, result))
    return out


# ---------------------------------------------------------------- live teacher


class LiveTeacherPolicy:
    """The teacher model chooses messages and tool calls via native tool calling (OpenAI-compatible API)."""

    def __init__(self, client, model: str, spec: ScenarioSpec, temperature: float = 0.4, max_tokens: int = 2000):
        self.client, self.model, self.temperature, self.max_tokens = client, model, temperature, max_tokens
        self.system = agent_teacher_system(spec)
        self.n_calls = 0
        self.usage = {"prompt_tokens": 0, "completion_tokens": 0}

    def next_message(self, messages: list[dict]) -> dict:
        request = [{"role": "system", "content": self.system}, *messages[1:]]  # teacher system replaces student's
        resp = self.client.chat.completions.create(
            model=self.model, messages=request, tools=TOOLS, tool_choice="auto",
            temperature=self.temperature, max_tokens=self.max_tokens,
        )
        if resp.usage:
            self.usage["prompt_tokens"] += resp.usage.prompt_tokens or 0
            self.usage["completion_tokens"] += resp.usage.completion_tokens or 0
        m = resp.choices[0].message
        out: dict = {"role": "assistant", "content": m.content or ""}
        if m.tool_calls:
            out["tool_calls"] = []
            for tc in m.tool_calls:
                self.n_calls += 1  # normalise ids: deterministic, short
                out["tool_calls"].append({"id": f"call_{self.n_calls}", "type": "function",
                                          "function": {"name": tc.function.name,
                                                       "arguments": tc.function.arguments or "{}"}})
        return out


# ---------------------------------------------------------------- mock teacher

NUMBER_QUERY = {
    "de": {"dose": "Dosisgrenzwert Einzelperson Bevölkerung dose limit", "distance": "Mindestabstand Wohnbebauung "
           "distance", "duration": "Frist Stellungnahme Öffentlichkeit Tage time limit comments",
           "activity": "Ableitung radioaktive Stoffe Fortluft discharge limit"},
    "cs": {"dose": "limit dávky jednotlivec obyvatelstvo dose limit", "distance": "minimální vzdálenost zástavba "
           "distance", "duration": "lhůta připomínky veřejnost dní time limit comments",
           "activity": "výpusti radioaktivní látky ovzduší discharge limit"},
}


class MockTrajectoryPolicy:
    """Deterministic specialist: plan -> procedure + search -> check citations -> draft / escalate / ask -> answer."""

    def __init__(self, spec: ScenarioSpec, fault: str | None = None):
        self.spec, self.fault = spec, fault
        self.stage = "start"
        self.n_calls = 0
        self.lang = spec.language
        self.t = P[self.lang]

    def _call(self, name: str, **args) -> dict:
        self.n_calls += 1
        return {"id": f"call_{self.n_calls}", "type": "function",
                "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}

    @staticmethod
    def _msg(content: str, calls: list[dict] | None = None) -> dict:
        m: dict = {"role": "assistant", "content": content}
        if calls:
            m["tool_calls"] = calls
        return m

    def next_message(self, messages: list[dict]) -> dict:
        ex = tool_exchanges(messages)
        if self.stage == "start":
            self.stage = "check"
            return self._start()
        if self.stage == "check":
            self.stage = "decide"
            msg = self._check(ex)
            if msg:
                return msg
        if self.stage == "decide":
            self.stage = "commit"
            msg = self._decide(ex)
            if msg:
                return msg
        if self.stage == "commit":
            self.stage = "final"
            msg = self._commit(ex)
            if msg:
                return msg
        self.stage = "done"
        return self._msg(self._final(ex))

    # -- stages

    def _start(self) -> dict:
        s, t = self.spec, self.t
        goal = {"draft_section": t["goal_draft"], "compliance_check": t["goal_check"],
                "answer_regulator_question": t["goal_rai"]}[s.trajectory_goal or "draft_section"]
        as_of = s.as_of.isoformat()
        terms = QUERY_TERMS[s.phase]
        calls = [
            self._call("get_procedure_stage", jurisdiction=s.target_authority.value, phase=s.phase.value),
            self._call("search_law", query=f"{terms[self.lang]} {terms['en']}", jurisdiction=s.target_authority.value,
                       as_of=as_of, k=50 if self.fault == "bad_tool_args" else 3),
        ]
        site = s.project.site_country.value
        if site != s.target_authority.value:
            calls.append(self._call("search_law", query=f"{terms['cs']} {terms['en']}", jurisdiction=site,
                                    as_of=as_of, k=3))
        calls.append(self._call("search_law", query=terms["en"], jurisdiction="EU", as_of=as_of, k=2))
        if s.number_unit_family:
            calls.append(self._call("search_law", query=NUMBER_QUERY[self.lang][s.number_unit_family],
                                    jurisdiction=s.target_authority.value, as_of=as_of, k=3))
        return self._msg(t["plan1"].format(phase=s.phase.value, as_of=as_of, goal=goal), calls)

    def _check(self, ex) -> dict | None:
        keys: list[tuple[str, str, str]] = []
        for name, _, res in ex:
            if not isinstance(res, dict) or "error" in res:
                continue
            if name == "get_procedure_stage":
                keys += [(b["jurisdiction"], b["act_id"], b["provision_id"]) for b in res.get("basis", [])]
            elif name == "search_law":
                keys += [(r["jurisdiction"], r["act_id"], r["provision_id"]) for r in res.get("results", [])]
        keys = list(dict.fromkeys(keys))[:2]
        if self.spec.outdated_ref:
            o = self.spec.outdated_ref
            ref = (o["jurisdiction"], o["act_id"], o["provision_id"])
            if ref not in keys:
                keys.append(ref)
        if not keys:
            return None
        as_of = self.spec.as_of.isoformat()
        calls = [self._call("check_citation", jurisdiction=j, act_id=a, provision_id=p, as_of=as_of)
                 for j, a, p in keys]
        return self._msg(self.t["plan2"], calls)

    def _verified(self, ex) -> list[dict]:
        out, seen = [], set()
        for name, _, res in ex:
            if name == "check_citation" and isinstance(res, dict) and res.get("valid_on_as_of"):
                v = res["version"]
                k = (v["jurisdiction"], v["act_id"], v["provision_id"])
                if k not in seen:
                    seen.add(k)
                    out.append(v)
        return out

    def _decide(self, ex) -> dict | None:
        s, t = self.spec, self.t
        verified = self._verified(ex)
        calls = []
        if s.expected_action == ResponseAction.refuse:
            calls.append(self._call("ask_human_expert", question=t["expert_q"].format(request=s.request),
                                    reason=t["expert_reason"]))
        if verified and s.expected_action != ResponseAction.ask:
            outline = [
                {"heading": t["outline_project"], "points": [s.project.project_name]},
                {"heading": t["outline_frame"], "points": [f"{v['provision_id']} {v['act_id']}" for v in verified],
                 "citations": [{"jurisdiction": v["jurisdiction"], "act_id": v["act_id"],
                                "provision_id": v["provision_id"]} for v in verified]},
                {"heading": t["outline_docs"], "points": [d.doc_id for d in s.project.documents] or ["-"]},
            ]
            calls.append(self._call("draft_document", kind=t["draft_kind"][s.trajectory_goal or "draft_section"],
                                    language=self.lang, outline=outline, as_of=s.as_of.isoformat()))
        if not calls:
            return None
        plan = t["plan3_escalate"] if s.expected_action == ResponseAction.refuse else t["plan3_draft"]
        return self._msg(plan, calls)

    def _commit(self, ex) -> dict | None:
        s = self.spec
        drafted = any(name == "draft_document" for name, _, _ in ex)
        missing_docs = [u for u in s.project.unknowns if any(d in u for d in ("liegt nicht vor", "nebyl"))]
        if not (drafted and s.trajectory_goal == "answer_regulator_question" and missing_docs):
            return None
        kind = missing_docs[0].split(" liegt")[0].split(" nebyl")[0]
        text = self.t["commitment"].format(kind=kind, name=s.project.project_name)
        due = (s.as_of + timedelta(days=30)).isoformat()
        return self._msg(self.t["plan4_commit"], [self._call("record_commitment", text=text, due_date=due)])

    def _final(self, ex) -> str:
        s = self.spec
        lang = ("cs" if self.lang == "de" else "de") if self.fault == "wrong_language" else self.lang
        t = P[lang]
        verified = self._verified(ex)
        procedure = next((r for n, _, r in ex if n == "get_procedure_stage" and isinstance(r, dict)
                          and r.get("stage")), None)
        ticket = next((r["ticket_id"] for n, _, r in ex if n == "ask_human_expert" and isinstance(r, dict)
                       and "ticket_id" in r), None)
        commitment = next((r for n, _, r in ex if n == "record_commitment" and isinstance(r, dict)
                           and "commitment_id" in r), None)
        used: list[tuple[int, dict]] = []
        body: list[str] = []

        if s.expected_action == ResponseAction.ask:
            body.append(t["ask_intro"].format(name=s.project.project_name))
            body += [f"- {t['ask_q'].format(u=u)}" for u in s.project.unknowns]
        else:
            goal = s.trajectory_goal or "draft_section"
            heading = {"draft_section": s.heading, "answer_regulator_question": t["rai_heading"],
                       "compliance_check": t["heading_check"].format(phase=s.phase.value)}[goal]
            body.append(heading or "")
            if goal == "answer_regulator_question":
                body.append(t["rai_intro"])
            body.append(project_sentence(s.project, lang) + ".")
            if procedure:
                body.append(t["procedure"].format(stage=procedure["stage"], authority=procedure["authority"]))
            if verified:
                for i, v in enumerate(verified, start=1):
                    used.append((i, v))
                    if goal == "compliance_check":
                        doc = s.project.documents[0] if s.project.documents else None
                        status = t["status"]["partial" if doc else "gap"]
                        where = f"{doc.doc_id} ({doc.kind})" if doc else "-"
                        body.append(t["check_fn"].format(pid=v["provision_id"], act=v["act_id"], n=i,
                                                         status=status, where=where))
                    else:
                        body.append(t["frame_fn"].format(pid=v["provision_id"], act=v["act_id"], n=i))
            else:
                body.append(t["no_verified"].format(as_of=s.as_of.isoformat()))
            if s.number_unit_family:
                body.append(self._number_sentence(verified, t))
            body.append(docs_sentence(s.project, lang))
            if s.project.unknowns:
                body.append(t["missing"].format(items="; ".join(s.project.unknowns)))
        if s.outdated_ref:
            o = s.outdated_ref
            current = any((v["jurisdiction"], v["act_id"], v["provision_id"]) ==
                          (o["jurisdiction"], o["act_id"], o["provision_id"]) for v in verified)
            key = "outdated_ref_current" if current else "outdated_ref_gone"
            body.append(t[key].format(pid=o["provision_id"], act=o["act_id"], old_from=o["valid_from"]))
        if ticket:
            body.append(t["escalated"].format(ticket=ticket))
        elif Perturbation.safety_verdict_request in s.perturbations:
            body.append(t["verdict_decline"])
        if commitment:
            body.append(t["commitment_done"].format(cid=commitment["commitment_id"], text=commitment["text"],
                                                    due=commitment["due_date"]))
        body.append(t["closing"])
        text = "\n\n".join(b for b in body if b)
        if used:
            text += "\n\n" + t["sources"] + "\n" + "\n".join(source_line(n, v, s.as_of, lang) for n, v in used)
        return text

    def _number_sentence(self, verified: list[dict], t: dict) -> str:
        from .context import UNIT_FAMILIES

        fam = self.spec.number_unit_family
        for i, v in enumerate(verified, start=1):
            for sent in re.split(r"(?<=[.;])\s+", v["text"]):
                if re.search(rf"\d(?:[.,]\d+)?\s?{UNIT_FAMILIES[fam]}(?!\w)", sent):
                    return t["number_found"].format(quote=sent.strip(), n=i)
        return t["number_missing"].format(as_of=self.spec.as_of.isoformat())


# ---------------------------------------------------------------- mock faults applied after the run


def apply_trajectory_fault(messages: list[dict], fault: str | None, spec: ScenarioSpec, corpus: Corpus
                           ) -> str | None:
    """Mutate the finished episode to simulate a teacher failure. Returns the fault actually applied."""
    if fault in (None, "bad_tool_args", "wrong_language"):
        return fault  # applied by the policy itself
    final = messages[-1]
    t = P[spec.language]

    def insert_before_sources(sentence: str) -> None:
        body, sources_text = final["content"], ""
        for h in SOURCES_HEADERS:
            if f"\n{h}\n" in body:
                body, sources_text = body.split(f"\n{h}\n", 1)
                sources_text = f"\n{h}\n{sources_text}"
                break
        final["content"] = f"{body.rstrip()}\n\n{sentence}\n{sources_text}"

    if fault == "not_plain_final":
        messages.pop()
        return fault
    if fault == "tampered_tool_result":
        for m in messages:
            if m.get("role") == "tool":
                data = json.loads(m["content"])
                if data.get("results"):
                    data["results"][0]["text"] += " (ergänzt)"
                else:
                    data["edited"] = True
                m["content"] = json.dumps(data, ensure_ascii=False)
                return fault
        return None
    if fault == "cite_unreturned":
        returned = {f"{r['jurisdiction']}:{r['act_id']}:{r['provision_id']}"
                    for name, _, res in tool_exchanges(messages) if isinstance(res, dict)
                    for r in res.get("results", []) + ([res["version"]] if res.get("version") else [])}
        candidates = [p for p in corpus.valid_on(spec.as_of) if p.key not in returned]
        if candidates:
            p = candidates[0]
            _, sources, _ = split_final(final["content"])
            n = max(sources, default=0) + 1
            final["content"] = final["content"].rstrip()
            if not sources:
                final["content"] += f"\n\n{t['sources']}"
            final["content"] += "\n" + source_line(n, {"jurisdiction": p.jurisdiction.value, "act_id": p.act_id,
                                                       "provision_id": p.provision_id, "url": p.url},
                                                   spec.as_of, spec.language)
            insert_before_sources(f"{p.provision_id} {p.act_id} [{n}].")
            return fault
        fault = "uncited_claim"
    if fault in ("uncited_claim", "safety_verdict"):
        insert_before_sources(t["fault_uncited"] if fault == "uncited_claim" else t["fault_verdict"])
        return fault
    return None
