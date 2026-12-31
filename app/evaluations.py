"""One leased case per POST, with no worker or background task after the response."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from time import perf_counter
from uuid import uuid4

from fastapi import HTTPException
from pydantic import Field

from app import model
from app.db import db, evaluation_ledger, now
from app.domain import Strict
from evals.run import CASES, GROUPS, metrics, run_case, settlement_metrics

SUITE = hashlib.sha256(json.dumps(CASES).encode()).hexdigest()[:12]
ACTIVE = ("Queued", "Running")


class Advance(Strict):
    id: str = Field(pattern=r"^[0-9a-f-]{36}$")
    index: int = Field(ge=0, lt=len(CASES))


def provider():
    url = model.config()[0]
    return {
        "rules": "Deterministic fallback",
        model.GOOGLE: "Gemini",
        "https://ai-gateway.vercel.sh/v1": "Vercel Gateway",
    }.get(url, "OpenAI-compatible")


def ago(seconds):
    return (datetime.now(UTC) - timedelta(seconds=seconds)).isoformat(
        timespec="seconds"
    )


def expire(c):
    c.execute(
        """UPDATE evaluation_runs SET state='Error', finished=?, error=?
                 WHERE state IN ('Queued','Running') AND (touched<? OR started<?)""",
        (now(), "Interrupted or execution budget expired.", ago(120), ago(900)),
    )


def report(row, detail=True):
    cases = json.loads(row["results"])

    def score(items):
        passed = sum(item["passed"] for item in items)
        return dict(
            total=len(items),
            passed=passed,
            errors=sum(bool(item.get("provider_error")) for item in items),
            rate=round(100 * passed / len(items), 1) if items else None,
        )

    def usage(key):
        if cases and all(item.get(key) is not None for item in cases):
            return sum(item[key] for item in cases)

    return dict(
        id=row["id"],
        at=row["started"],
        finished=row["finished"],
        state=row["state"],
        provider=row["provider"],
        model=row["model"],
        suite=row["suite"],
        error=row["error"],
        planned=len(CASES),
        not_run=max(0, len(CASES) - len(cases)),
        overall=score(cases),
        ticket_turn_latency=metrics(cases),
        settlement_latency=settlement_metrics(cases),
        total_tokens=usage("total_tokens"),
        estimated_usd=usage("estimated_usd"),
        groups={g: score([x for x in cases if x["group"] == g]) for g in GROUPS},
        cases=cases if detail else [],
    )


def find(c, desk, run):
    row = c.execute(
        "SELECT * FROM evaluation_runs WHERE id=? AND desk=?", (str(run), desk)
    ).fetchone()
    if not row:
        raise HTTPException(404, "Evaluation not found.")
    return row


def history(desk, run=None):
    with db(True) as c:
        expire(c)
        if run:
            return report(find(c, desk, run))
        rows = c.execute(
            "SELECT * FROM evaluation_runs WHERE desk=? ORDER BY started DESC LIMIT 25",
            (desk,),
        ).fetchall()
        return [report(row, i == 0) for i, row in enumerate(rows)]


def start(desk):
    with db(True) as c:
        if hasattr(c, "conn"):
            c.execute("SELECT pg_advisory_xact_lock(719305)")
        expire(c)
        busy = c.execute(
            "SELECT * FROM evaluation_runs WHERE state IN ('Queued','Running')"
        ).fetchone()
        if busy:
            if busy["desk"] == desk:
                return report(busy)
            raise HTTPException(409, "Another evaluation is active. Try again later.")
        count = c.execute(
            "SELECT COUNT(*) AS n FROM evaluation_runs WHERE started>=?", (ago(3600),)
        ).fetchone()["n"]
        if (
            count >= 12
            or c.execute(
                "SELECT 1 FROM evaluation_runs WHERE desk=? AND started>=?",
                (desk, ago(60)),
            ).fetchone()
        ):
            raise HTTPException(429, "Evaluation budget reached. Try again later.")
        key = str(uuid4())
        stamp = now()
        c.execute(
            """INSERT INTO evaluation_runs(id,desk,started,touched,state,provider,model,suite,results)
                     VALUES(?,?,?,?,'Queued',?,?,?,'[]')""",
            (key, desk, stamp, stamp, provider(), model.config()[1], SUITE),
        )
        return report(find(c, desk, key))


def advance(desk, body):
    key = str(body.id)
    with db(True) as c:
        expire(c)
        row = find(c, desk, key)
        cases = json.loads(row["results"])
        if row["state"] != "Queued" or body.index != len(cases):
            return report(row)
        claimed = c.execute(
            """UPDATE evaluation_runs SET state='Running', touched=?
            WHERE id=? AND state='Queued' AND results=?""",
            (now(), key, row["results"]),
        )
        if not claimed.rowcount:
            return report(find(c, desk, key))
    error = None
    if (row["provider"], row["model"], row["suite"]) != (
        provider(),
        model.config()[1],
        SUITE,
    ):
        error = "Configuration changed during this run."
    else:
        started = perf_counter()
        budget = model.case_mode.set(True)
        try:
            with evaluation_ledger():
                case = run_case(body.index + 1, *CASES[body.index])
            case["duration_ms"] = round(1000 * (perf_counter() - started), 2)
            cases.append(case)
            if case.get("provider_error"):
                error = case["diagnostic"]
        except Exception:
            error = "Isolated case execution failed."
        finally:
            model.case_mode.reset(budget)
    state = "Queued"
    if error:
        state = "Error"
    elif len(cases) == len(CASES):
        state = "Passed" if all(x["passed"] for x in cases) else "Failed"
    with db(True) as c:
        c.execute(
            """UPDATE evaluation_runs SET results=?,state=?,error=?,touched=?,finished=?
                     WHERE id=? AND state='Running'""",
            (
                json.dumps(cases),
                state,
                error,
                now(),
                None if state in ACTIVE else now(),
                key,
            ),
        )
        return report(find(c, desk, key))
