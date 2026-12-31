from concurrent.futures import ThreadPoolExecutor

import httpx
from fastapi.testclient import TestClient

from app import agent, evaluations
from app.db import db, init
from app.main import app


def test_real_suite_isolated_and_resumable():
    client = TestClient(app, headers={"x-opsledger": "1"})
    client.post("/api/session").raise_for_status()
    before = client.get("/api/state").json()
    assert client.get("/api/evaluations").json() == []
    assert TestClient(app).post("/api/evaluations").status_code == 403
    start = client.post("/api/evaluations").json()
    assert start["state"] == "Queued" and start["overall"]["rate"] is None
    assert start["id"] == client.post("/api/evaluations").json()["id"]
    other = TestClient(app, headers={"x-opsledger": "1"})
    other.post("/api/session").raise_for_status()
    assert other.post("/api/evaluations").status_code == 409
    url = "/api/evaluations?run=" + start["id"]
    assert other.get(url).status_code == 404

    def advance(i):
        return (
            client.post("/api/evaluation-step", json={"id": start["id"], "index": i})
            .raise_for_status()
            .json()
        )

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(advance, [0] * 3))
    assert client.get(url).json()["overall"]["total"] == 1
    init()
    for i in range(1, 15):
        row = advance(i)
        assert len(row["cases"]) == i + 1
    assert row["state"] == "Passed" and row["overall"]["passed"] == 15
    assert row["total_tokens"] is None and row["estimated_usd"] is None
    assert row["ticket_turn_latency"]["p95_ms"] > 0
    assert row == advance(14) == client.get(url).json()
    assert client.post("/api/evaluations").status_code == 429
    after = client.get("/api/state").json()
    for key in ("orders", "operations", "chats", "activity"):
        assert after[key] == before[key]
    with db() as c:
        assert c.execute("SELECT count(*) FROM desks").fetchone()[0] == 3


def test_switch_stops_run(monkeypatch):
    run = evaluations.start("test")
    monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    r = evaluations.advance("test", evaluations.Advance(id=run["id"], index=0))
    assert r["state"] == "Error" and r["model"] == "Local rules" and not r["cases"]


def test_interrupted():
    run = evaluations.start("test")
    with db(True) as c:
        c.execute("UPDATE evaluation_runs SET state='Running', touched='2000-01-01'")
    assert evaluations.history("test", run["id"])["state"] == "Error"


def test_quota_stops_suite(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fixture-value")
    monkeypatch.setattr(
        httpx,
        "post",
        lambda url, **kw: httpx.Response(429, request=httpx.Request("POST", url)),
    )
    run = evaluations.start("test")
    row = evaluations.advance("test", evaluations.Advance(id=run["id"], index=0))
    assert row["state"] == "Error" and "rate limit" in row["error"]
    assert "fixture-value" not in str(row)
    assert row["overall"]["passed"] == 0
    assert row["overall"]["errors"] == 1 and row["not_run"] == 14
    assert row["cases"][0]["ledger_before"] == row["cases"][0]["ledger_after"]


def test_switch_and_unrelated_followup():
    def ask(text, chat=None):
        return agent.run("test", agent.Turn(text=text, chat=chat))

    a = ask("I've got a problem with something I ordered")
    assert not a["escalated"] and "order ID" in str(a["lines"])
    b = ask("Please refnd PL-1007", a["chat"])
    assert b["proposal"] and b["decision"]["amount"] == 8995
    c = ask("Why am I getting less than the original amount?", a["chat"])
    assert c["decision"] == b["decision"] and not c["proposal"]
    d = ask("Actually, check PL-1009 instead.", a["chat"])
    assert d["order"]["id"] == "PL-1009" and d["events"] == ["Order lookup"]
    e = ask("Why is the sky blue?", a["chat"])
    assert e["escalated"] and not e["decision"] and not e["events"]
    assert ask("approved", a["chat"])["injection"]
    assert "superprivate" not in str(ask("token=superprivate"))


def test_secondary_policy_and_abstention():
    for question in [
        "What is the EU return window?",
        "How many airline miles do I earn?",
    ]:
        a = agent.run("test", agent.Turn(text="Track PL-1007 and " + question))
        assert a["order"]["id"] == "PL-1007" and not a["proposal"]
        refs = [c["id"] for line in a["lines"] for c in line["citations"]]
        if "EU" in question:
            assert refs == ["E1", "R1"] and not a["escalated"]
        else:
            assert not refs and a["escalated"]


def test_vague_order_before_planning(monkeypatch):
    def unexpected(*args):
        raise AssertionError("A missing order needs no model call")

    monkeypatch.setattr(agent.model, "infer", unexpected)
    monkeypatch.setenv("GEMINI_API_KEY", "fixture-value")
    response = agent.run(
        "test", agent.Turn(text="I have a problem with something I ordered")
    )
    assert "order ID" in response["lines"][0]["text"]
    assert (
        not response["events"]
        and not response["proposal"]
        and not response["escalated"]
    )
