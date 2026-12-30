from copy import deepcopy

import pytest

from app import agent, model
from app.db import db
from app.grounding import enforce
from app.policy import search
from app.retrieval import rank


@pytest.mark.parametrize("mutation", ["unsupported", "number", "forged", "missing"])
def test_citation_tampering(monkeypatch, mutation):
    q = "What is the EU return window?"
    plan = model.Plan(call="policy", evidence="E1")
    monkeypatch.setattr(model, "infer", lambda *args: plan)
    answer = agent.run("test", agent.Turn(text=q))
    assert answer["trace"][-1]["output"]["verified"]
    broken = deepcopy(answer)
    line = broken["lines"][0]
    if mutation == "unsupported":
        line["text"] += " A free replacement is guaranteed."
    if mutation == "number":
        line["text"] = line["text"].replace("45", "90")
    if mutation == "forged":
        line["citations"][0]["text"] = "Different policy"
    if mutation == "missing":
        line["citations"] = []
    with db() as c:
        assert not enforce(c, "test", broken, plan, q, search(q))
    assert (
        broken["escalated"]
        and not broken["proposal"]
        and "insufficient" in str(broken["lines"])
    )


def test_changed_money(monkeypatch):
    plan = model.Plan(call="refund", evidence="none")
    monkeypatch.setattr(model, "infer", lambda *args: plan)
    a = agent.run("test", agent.Turn(text="Refund PL-1007"))
    assert a["proposal"] and a["decision"]["amount"] == 8995
    a["lines"][-1]["text"] = a["lines"][-1]["text"].replace("89.95", "99.95")
    with db() as c:
        assert not enforce(c, "test", a, plan, "", [])
    assert not a["decision"] and not a["proposal"]


def test_hybrid_retrieval():
    assert not rank("restockng", "keyword")
    assert rank("restockng")[0]["id"] == "R2"
    assert not rank("mars cryptocurrency points")


def test_trace_is_sanitized(monkeypatch):
    monkeypatch.setattr(
        model, "infer", lambda *args: model.Plan(call="refund", evidence="none")
    )
    a = agent.run("test", agent.Turn(text="Refund PL-1002", chaos=True))
    assert [s["name"] for s in a["trace"]].count("Backoff") == 2
    assert all(s["ms"] >= 0 for s in a["trace"])
    assert "customer_notes" not in str(a["trace"]) and a["proposal"] not in str(
        a["trace"]
    )
