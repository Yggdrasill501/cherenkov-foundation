import json

import pytest

from cherenkov.schemas import ComplianceItem, DraftSection
from datagen import build_train, generate
from datagen.common import load_corpus, read_jsonl, write_jsonl
from datagen.targets import RefusalOrQuestion
from datagen.validate import Validator


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """Fixture corpus -> mock generate -> validate -> build_train, all inside a temp dir."""
    tmp = tmp_path_factory.mktemp("datagen")
    assert generate.main(["--cc", "de", "--max-examples", "40", "--seed", "3", "--corpus", "fixtures",
                          "--out-dir", str(tmp)]) == 0
    loaded = load_corpus("fixtures")
    v = Validator(loaded.corpus, "de", loaded.fingerprint)
    accepted = []
    for rec in read_jsonl(tmp / "raw-mock-s3.jsonl"):
        r, _, out = v.check(rec)
        if not r:
            accepted.append({**rec, **out})
    write_jsonl(tmp / "validated.jsonl", accepted)
    assert build_train.main(["--cc", "de", "--input", str(tmp / "validated.jsonl"), "--out-dir", str(tmp)]) == 0
    return tmp, accepted


def test_train_file_format(built):
    tmp, accepted = built
    train = list(read_jsonl(tmp / "train_de.jsonl"))
    ev = list(read_jsonl(tmp / "eval_de.jsonl"))
    assert train and ev and len(train) + len(ev) == len(accepted)
    for ex in train + ev:
        assert set(ex) <= {"messages", "tools"}
        roles = [m["role"] for m in ex["messages"]]
        assert roles[0] == "system" and roles[1] == "user" and roles[-1] == "assistant"
        last = ex["messages"][-1]
        assert last["content"].strip() and "tool_calls" not in last
        if "tools" in ex:  # agent trajectory: tool calls answered by tool messages, natural-language answer
            calls = {tc["id"] for m in ex["messages"] for tc in m.get("tool_calls") or []}
            answers = {m["tool_call_id"] for m in ex["messages"] if m["role"] == "tool"}
            assert calls and calls == answers
            for m in ex["messages"]:
                for tc in m.get("tool_calls") or []:
                    assert tc["type"] == "function" and isinstance(json.loads(tc["function"]["arguments"]), dict)
            assert not last["content"].lstrip().startswith("{")
        else:  # one-shot: assistant content is a schema-valid JSON target
            data = json.loads(last["content"])
            model = (ComplianceItem if "requirement" in data else DraftSection if "paragraphs" in data
                     else RefusalOrQuestion)
            model.model_validate(data)
            assert roles == ["system", "user", "assistant"]


def test_meta_flags_mock_and_fixture(built):
    tmp, _ = built
    meta = json.loads((tmp / "train_de.meta.json").read_text())
    assert meta["contains_mock"] is True and meta["corpus_is_fixture"] is True
    assert meta["trajectories_train"] + meta["trajectories_eval"] > 0


def test_split_is_seeded_and_disjoint():
    rows = [{"id": f"x{i}", "task_type": "draft_section" if i % 2 else "agent_trajectory"} for i in range(40)]
    a = build_train.split(rows, 0.2, seed=1)
    b = build_train.split(list(reversed(rows)), 0.2, seed=1)
    assert [r["id"] for r in a[1]] == [r["id"] for r in b[1]]
    assert not {r["id"] for r in a[0]} & {r["id"] for r in a[1]}
    assert len(a[1]) == 8


def test_to_chat_example_rejects_non_answer_ending():
    msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"},
            {"role": "assistant", "content": "", "tool_calls": [
                {"id": "call_1", "type": "function", "function": {"name": "search_law", "arguments": "{}"}}]}]
    with pytest.raises(ValueError):
        build_train.to_chat_example(msgs)
