"""Conservative English routing when no inference provider is configured."""

import re
from app.policy import tokens


def route(text, context, hits):
    from app.model import DialoguePlan

    def plan(call, mode="request", section="none"):
        return DialoguePlan(
            call=call,
            mode=mode,
            reference="current",
            evidence=section,
            search="",
            sentence="",
        )

    q = text.lower().strip()
    terms = tokens(q)
    if re.fullmatch(r"(hi|hey|hello|help|thanks)[!. ]*", q):
        return plan("help")
    if re.search(r"\b(compare|versus|vs)\b", q):
        return plan("refund", "compare")
    if re.search(r"\b(already refunded|refund status)\b", q):
        return plan("refund", "explain")
    if re.search(r"\b(status|track|where|look up|show order)\b", q):
        return plan("order_lookup")
    if re.fullmatch(r"(?:pl[- ]?)?\d{4}", q):
        return plan("order_lookup")
    specific = (
        context.get("order")
        or context.get("active_order")
        or re.search(r"\b(?:pl[- ]?)?\d{4}\b", q)
    )
    if (
        re.search(r"\b(prepare|start|request|issue)\b.*\brefund\b", q)
        and "cancel" not in terms
    ):
        return plan("refund")
    if (
        specific
        and re.search(r"\b(cancel|stop dispatch)\b", q)
        and not re.search(r"\b(policy|rules)\b", q)
    ):
        return plan("cancel")
    if specific and re.search(
        r"\b(why|deduction|eligible|eligibility|how much|explain|estimate)\b", q
    ):
        return plan("refund", "explain")
    if (
        re.search(r"\b(refund|cancel|return|money back)\b", q)
        and (
            specific
            or re.search(
                r"\b(want|need|please|would like|can i get|request|my order)\b|^(refund|cancel|return)\b(?! policy)",
                q,
            )
        )
        and not re.search(r"\b(policy|window|rules|warranty|deadline)\b", q)
    ):
        return plan("cancel" if "cancel" in terms else "refund")
    if hits:
        for topic, section in [
            ({"warranty"}, "W1"),
            ({"enterprise", "fee"}, "A1"),
            ({"defective", "fee"}, "D1"),
            ({"eu", "return"}, "E1"),
            ({"restocking"}, "R2"),
            ({"return", "window"}, "R1"),
            ({"refund", "policy"}, "R1"),
            ({"dispatch"}, "S1"),
            ({"cancel"}, "C1"),
            ({"fraud"}, "F1"),
            ({"chargeback"}, "P1"),
        ]:
            if topic <= terms and section in hits:
                return plan("policy", section=section)
    return plan("unsupported")
