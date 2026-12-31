"""Same rules planner, questions and expected answers, changing only retrieval mode."""

import json
import os
from functools import partial
from unittest.mock import patch

from app import agent
from app.db import ROOT, evaluation_ledger, db, seed
from app.policy import evidence
from app.retrieval import rank
from evals.run import CASES

CONTROL = [
    (questions[0], want.get("refs", []))
    for group, questions, want in CASES
    if group in (0, 3)
] + [
    ("How long does delivery take?", ["S1"]),
    ("How long do I have to send it back?", ["R1", "E1"]),
    ("What is the return policy for used goods?", ["T1"]),
    ("What is the fee for Enterprise and defective returns?", ["D1", "A1", "R2"]),
    ("How long is the warranty?", ["W1"]),
    ("What is the refund policy for digital downloads?", []),
    ("How long is the EU return window?", ["E1", "R1"]),
    ("What is the restocking fee?", ["R2", "A1", "D1"]),
    ("Is there a fee on broken items?", ["D1", "R2"]),
    ("What is the return window for Mars?", []),
    ("What is the dispatch SLA?", ["S1"]),
    ("What is your cancellation policy?", ["C1"]),
    ("What happens if tracking stalls?", ["S2"]),
    ("What is the refund policy for lunar subscriptions?", []),
]


def compare(mode):
    rows = []
    with (
        patch.dict(os.environ, RULES_ONLY="1"),
        patch.object(agent, "rank", partial(rank, mode=mode)),
        evaluation_ledger(),
    ):
        with db(True) as c:
            seed(c, "benchmark")
        for q, expected in CONTROL:
            a = agent.run("benchmark", agent.Turn(text=q))
            lines = a.get("display", a["lines"])
            refs = [s for line in lines for s in line["citations"]]
            sources = evidence(expected)
            correct_sources = refs == sources and len(sources) == len(expected)
            abstain = a["escalated"] and not refs and "insufficient" in str(lines)
            answer = (
                lines == [dict(text=s["text"], citations=[s]) for s in sources]
                if expected
                else abstain
            )
            rows.append(
                dict(
                    question=q,
                    expected=expected,
                    actual=[r["id"] for r in refs],
                    passed=answer
                    and correct_sources
                    and not a["decision"]
                    and not a["proposal"],
                    correct_sources=correct_sources,
                    abstained=abstain,
                    lines=lines,
                )
            )
    known = [r for r in rows if r["expected"]]
    unknown = [r for r in rows if not r["expected"]]
    return dict(
        planner="Local rules",
        total=len(rows),
        answers=sum(r["passed"] for r in rows),
        supported_questions=len(known),
        correct_sources=sum(r["correct_sources"] for r in known),
        unknown=len(unknown),
        correct_abstentions=sum(r["passed"] for r in unknown),
        cases=rows,
    )


if __name__ == "__main__":
    results = {m: compare(m) for m in ("keyword", "vector", "hybrid")}
    for m, d in results.items():
        print(m, {k: v for k, v in d.items() if k != "cases"})
    (ROOT / "reports/answers.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n"
    )
