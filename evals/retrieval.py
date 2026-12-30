"""Measure rank of the controlling section, including typographical errors."""

import json

from app.db import ROOT
from app.retrieval import rank

QUERIES = [
    ("enterprise restocking fees", "A1"),
    ("EU return window", "E1"),
    ("verified defective item fee", "D1"),
    ("shipping and SLA", "S1"),
    ("account takeover", "F2"),
    ("chargeback", "P1"),
    ("approval", "H2"),
    ("inspection", "T1"),
    ("restocking fee", "R2"),
    ("carrier trace", "S2"),
    ("fraud hold", "F1"),
    ("before dispatch", "C1"),
    ("warrnty", "W1"),
    ("enterprize waiver", "A1"),
    ("chargebacks", "P1"),
    ("restockng", "R2"),
    ("disputes", "P1"),
    ("regional exceptions", "E1"),
    ("payment dispute", "P1"),
    ("manual review", "H1"),
]


def compare():
    result = {}
    for mode in ["keyword", "vector", "hybrid"]:
        rows = []
        for question, expected in QUERIES:
            ids = [r["id"] for r in rank(question, mode)]
            rows.append(
                dict(
                    query=question,
                    expected=expected,
                    retrieved=ids,
                    rank=ids.index(expected) + 1 if expected in ids else None,
                )
            )
        result[mode] = dict(
            top1=sum(r["rank"] == 1 for r in rows),
            top5=sum(bool(r["rank"]) for r in rows),
            total=len(rows),
            mrr5=round(sum(1 / r["rank"] for r in rows if r["rank"]) / len(rows), 4),
            rows=rows,
        )
    return result


if __name__ == "__main__":
    result = compare()
    (ROOT / "reports/retrieval.json").write_text(json.dumps(result, indent=2) + "\n")
    for k, v in result.items():
        print(k, {f: x for f, x in v.items() if f != "rows"})
