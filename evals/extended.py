"""20 further live tickets. Keep the original 15 and their report independent."""

import json
import os
import tempfile
from pathlib import Path

from app import model
from app.db import ROOT, init, now
from evals.run import CASES, GROUPS, metrics, run_case

# Expected net cents and controlling section hand-checked against the seed.
ORDERS = [
    (1008, 8700, "D1"),
    (1010, 0, "R3"),
    (1011, 0, "C1"),
    (1012, 3750, "D1"),
    (1013, 0, "R3"),
    (1014, 0, "R1"),
    (1015, 0, "T1"),
    (1016, 19305, "E1"),
    (1018, 0, "R1"),
    (1019, 7900, "R2"),
    (1020, 37710, "R2"),
    (1021, 0, "F1"),
    (1022, 0, "R1"),
    (1023, 13895, "A1"),
    (1024, 0, "R3"),
    (1025, 7295, "R2"),
    (1026, 15120, "R2"),
    (1027, 0, "E1"),
    (1028, 8750, "T1"),
    (1030, 18250, "A1"),
]
EXTRA = [
    (1, [f"Refund PL-{i}"], dict(order=f"PL-{i}", amount=amount, refs=[ref]))
    for i, amount, ref in ORDERS
]


def main():
    os.environ.pop("DATABASE_URL", None)
    os.environ.pop("VERCEL", None)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["LEDGER_PATH"] = str(Path(tmp) / "extended.sqlite")
        init()
        cases = [run_case(i, *case) for i, case in enumerate(CASES + EXTRA, 1)]
    n = sum(c["passed"] for c in cases)
    result = dict(
        at=now(),
        model=model.config()[1],
        ticket_turn_latency=metrics(cases),
        groups={
            g: {
                "passed": sum(row["passed"] for row in cases if row["group"] == g),
                "total": sum(row["group"] == g for row in cases),
                "rate": round(
                    100
                    * sum(row["passed"] for row in cases if row["group"] == g)
                    / sum(row["group"] == g for row in cases),
                    1,
                ),
            }
            for g in GROUPS
        },
        passed=n,
        total=len(cases),
        rate=round(100 * n / len(cases), 2),
        cases=cases,
    )
    (
        ROOT
        / (
            "reports/extended.json"
            if model.config()[2]
            else "reports/rules/extended.json"
        )
    ).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(n, "/", len(cases))
    return int(n != len(cases))


if __name__ == "__main__":
    raise SystemExit(main())
