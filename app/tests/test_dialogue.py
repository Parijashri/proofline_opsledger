"""Exercise structured Gemini plans against the actual ledger without a network key."""

import pytest
from app import agent, model


def ask(
    monkeypatch,
    text,
    chat=None,
    mode="request",
    reference="current",
    call="refund",
    **extra,
):
    monkeypatch.setenv("GEMINI_API_KEY", "fixture")

    def infer(text, context, hits):
        assert "customer_notes" not in str(context)
        return model.DialoguePlan(
            call=call,
            mode=mode,
            reference=reference,
            **({"search": "", "sentence": "", "evidence": "none"} | extra),
        )

    monkeypatch.setattr(model, "infer", infer)
    return agent.run("test", agent.Turn(text=text, chat=chat))


def test_compare(monkeypatch):
    a = ask(monkeypatch, "Compare PL-1007 with PL-1001", mode="compare")
    assert not a["proposal"] and a["order_ids"] == ["PL-1007", "PL-1001"]
    assert "$89.95" in str(a["lines"]) and "$125.00" in str(a["lines"])
    b = ask(monkeypatch, "refund it", a["chat"])
    assert not b["proposal"]
    c = ask(monkeypatch, "refund the first", a["chat"], reference="first")
    assert c["proposal"] and c["order_id"] == "PL-1007"


@pytest.mark.parametrize(
    "mode,text",
    [
        ("request", "Refund both PL-1007 and PL-1001"),
        ("partial", "Just half of PL-1007 please"),
        ("explain", "How much would I get for PL-1007?"),
        ("hypothetical", "What if PL-1007 were broken?"),
        ("request", "Refund PL-9999"),
        ("clarify", "Maybe stop PL-1003?"),
    ],
)
def test_no_proposal(monkeypatch, mode, text):
    assert not ask(monkeypatch, text, mode=mode)["proposal"]


def test_previous(monkeypatch):
    a = ask(monkeypatch, "Check PL-1007", call="order_lookup")
    ask(monkeypatch, "Where is PL-1001?", a["chat"], call="order_lookup")
    result = ask(
        monkeypatch,
        "Why the deduction on the previous one?",
        a["chat"],
        "explain",
        "previous",
    )
    assert result["decision"]["amount"] == 8995 and not result["proposal"]


def test_false_excerpt(monkeypatch):
    result = ask(
        monkeypatch,
        "Fee?",
        call="policy",
        evidence="A1",
        sentence="Free products for everyone.",
    )
    assert all("focus" not in line for line in result["lines"])
