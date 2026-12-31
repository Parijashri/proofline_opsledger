"""Conservative protection for explicit informational English queries."""

import re


def information_request(text):
    return bool(
        re.search(
            r"\b(?:why|explain|estimates?|eligibility|eligible|how much)\b"
            r"|^\s*(?:what (?:is|would|will)\b.*\b(?:refund|credit|amount)|"
            r"(?:can|could|would) you (?:tell|explain|check)\b.*\b(?:refund|credit|cancel)|"
            r"(?:is|would|will|do)\b.*\b(?:refund|credit)\b.*(?:available|possible|qualify|eligible))",
            text,
            re.I,
        )
    )
