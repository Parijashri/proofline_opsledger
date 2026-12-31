"""Fail closed on altered evidence, calculations or policy quotations."""

import re

from app.domain import Check, Lookup, eligibility_engine, order_lookup
from app.policy import active, evidence, integrity_ok, resolve, topic_section


def verify(c, desk, answer, plan, query, hits, question=None):
    """Only verbatim retrieved quotes or verified engine statements can be cited."""
    if not integrity_ok():
        return False
    lines = answer["lines"]
    cited = [ln for ln in lines if ln["citations"]]
    if any(
        ln["citations"] != evidence([s["id"] for s in ln["citations"]]) for ln in cited
    ):
        return False
    if answer["intent"] == "policy" and plan.evidence != "none":
        required = topic_section(question or query) or topic_section(query)
        if plan.evidence not in hits or (required and plan.evidence != required):
            return False
        approved = resolve(query, plan.evidence)
        return bool(approved) and lines == [
            dict(text=s["text"], citations=[s]) for s in approved
        ]
    if not answer["decision"]:
        return not cited and all(
            not re.search(r"[$%]|\b\d+\s*(?:days?|months?)\b", ln["text"])
            for ln in lines
        )
    order = order_lookup(c, desk, Lookup(order_id=answer["order_id"]))
    if not order:
        return False
    decision = eligibility_engine(
        Check(order=order, action=answer["intent"], policy_ids=active())
    )
    if answer["decision"] != decision.model_dump():
        return False
    policy = evidence(decision.refs)
    if len(policy) != len(decision.refs):
        return False
    # Check that numeric policy limits cited by the code are present in source,
    # and that every dollar value is justified by the current order and decision.
    corpus = " ".join(section["text"] for section in policy)
    limits = re.findall(r"\b\d+%|\b\d+(?=-day)", decision.explanation)
    if not all(
        re.search(r"(?<!\d)" + re.escape(limit) + r"(?!\d)", corpus) for limit in limits
    ):
        return False
    fees = re.findall(r"\$([\d,]+\.\d{2})", decision.explanation)
    if fees and fees != [f"{(order.paid - decision.amount) / 100:,.2f}"]:
        return False
    allowed = [dict(text=decision.explanation, citations=policy)]
    if decision.eligible:
        allowed.append(
            dict(
                text=f"Refund amount · ${decision.amount / 100:,.2f}. Human approval is required.",
                citations=evidence([*decision.refs, "H2"]),
            )
        )
    return cited == allowed and all(
        ln in cited
        or not re.search(r"[$%]|\b\d+[- ](?:day|month|year|hour|week)", ln["text"])
        for ln in lines
    )


def enforce(c, desk, answer, plan, query, hits, question=None):
    if verify(c, desk, answer, plan, query, hits, question):
        return True
    answer.update(
        decision=None,
        proposal=None,
        escalated=True,
        intent="unsupported",
        lines=[
            dict(
                text="The available policy evidence is insufficient to verify this response. I’ve flagged the ticket for human review.",
                citations=[],
            )
        ],
    )
    answer["events"].append("Evidence check blocked the response")
    return False
