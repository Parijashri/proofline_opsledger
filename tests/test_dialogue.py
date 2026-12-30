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


def test_draft_guard(monkeypatch):
    from app import dialogue

    monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    assert not dialogue.supported("You get $999.", ["Refund within 30 days"])
    assert not dialogue.supported("Return within 60 days.", ["Refund within 30 days"])
    monkeypatch.setattr(dialogue, "supported", lambda *a: True)
    answer = ask(
        monkeypatch,
        "Is the fee waived for Enterprise?",
        call="policy",
        evidence="A1",
        draft="Enterprise customers don’t pay the restocking fee.",
    )
    assert answer["display"][0]["citations"][0]["id"] == "A1"
    assert not answer["proposal"]


def test_verifier_down(monkeypatch):
    import httpx

    def offline(*args, **kwargs):
        raise httpx.ReadTimeout("offline")

    monkeypatch.setattr(httpx.Client, "post", offline)
    answer = ask(
        monkeypatch,
        "Why the deduction on PL-1007?",
        mode="explain",
        draft="The delivery date matters here.",
    )
    assert (
        "display" not in answer
        and answer["decision"]["amount"] == 8995
        and not answer["proposal"]
    )


def test_estimate_carries_forward(monkeypatch):
    a = ask(monkeypatch, "What would I get if I sent it back?", mode="explain")
    b = ask(monkeypatch, "PL-1007", a["chat"])
    assert not b["proposal"] and b["decision"]["amount"] == 8995
    c = ask(monkeypatch, "PL-1001", a["chat"])
    assert not c["proposal"] and c["decision"]["amount"] == 12500


@pytest.mark.parametrize(
    "reference", ["first", "previous", "second", "unclear", "current"]
)
def test_no_guessed_payment_target(monkeypatch, reference):
    a = ask(monkeypatch, "Compare PL-1007 with PL-1001", mode="compare")
    b = ask(monkeypatch, "Refund it", a["chat"], reference=reference)
    assert b["mode"] == "clarify" and not b["decision"] and not b["proposal"]
    assert all(key in str(b["lines"]) for key in a["order_ids"])


@pytest.mark.parametrize("provider", ["rules", "gemini"])
def test_explicit_estimates_do_not_depend_on_planner(monkeypatch, provider):
    if provider == "gemini":
        monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    else:
        monkeypatch.setenv("RULES_ONLY", "1")

    def unexpected(*args):
        pytest.fail("Explicit comparisons must work without provider inference")

    monkeypatch.setattr(model, "infer", unexpected)
    chat = None
    for text in [
        "Please compare PL-1007 and PL-1001, just estimates.",
        "Compare the refunds on PL-1007 and PL-1001",
    ]:
        result = agent.run("test", agent.Turn(text=text, chat=chat))
        chat = result["chat"]
        assert result["mode"] == "compare"
        assert result["order_ids"] == ["PL-1007", "PL-1001"]
        assert not result["proposal"]
        assert "$89.95" in str(result["lines"]) and "$125.00" in str(result["lines"])


def test_plural_estimates_are_read_only(monkeypatch):
    result = ask(monkeypatch, "PL-1007, refund estimates only please")
    assert result["mode"] == "explain" and not result["proposal"]


def test_compare_after_defect_question(monkeypatch):
    a = ask(monkeypatch, "How much would I get for PL-1007?", mode="explain")
    b = ask(
        monkeypatch, "Why is the amount lower than I paid?", a["chat"], mode="explain"
    )
    c = ask(
        monkeypatch,
        "If it arrived broken would that change the deduction?",
        b["chat"],
        mode="hypothetical",
        call="policy",
        evidence="D1",
    )
    assert c["mode"] == "hypothetical"
    d = ask(
        monkeypatch, "Please compare PL-1007 and PL-1001, just estimates.", c["chat"]
    )
    assert d["mode"] == "compare" and not d["proposal"]
    assert d["order_ids"] == ["PL-1007", "PL-1001"]
