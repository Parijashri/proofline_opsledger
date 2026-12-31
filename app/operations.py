"""Approval-bound business writes and resumable ledger settlement."""

import json
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
from fastapi import HTTPException
from pydantic import Field

from app.db import db, now, record
from app.domain import (
    Action,
    Check,
    Decision,
    Lookup,
    OrderID,
    Strict,
    eligibility_engine,
    order_lookup,
)
from app.policy import active, evidence, integrity_ok
from app.trace import step

TRANSIENT = "PL-1002"
TIMEOUT = "PL-1003"
IN_FLIGHT = ("Approved", "Shipment cancelled", "Timed out")


class Execute(Strict):
    key: str = Field(
        pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
    )
    order_id: OrderID
    amount: int = Field(gt=0)
    action: Action
    approve: bool


class Outcome(Strict):
    key: str
    chat: str
    order_id: OrderID
    customer: str
    amount: int = Field(gt=0)
    action: Action
    state: str
    events: list[str]
    decision: Decision
    citations: list[dict[str, str]]
    chaos: bool
    paid: int = Field(gt=0)


def analyze(order, action):
    if not integrity_ok():
        reason = "Policy evidence needs review. No refund can be approved."
        return Decision(
            eligible=False,
            amount=0,
            explanation=reason,
            rule="Policy integrity",
            refs=[],
            rejection=reason,
        )
    return eligibility_engine(Check(order=order, action=action, policy_ids=active()))


def lookup_with_retry(c, desk, request, chaos, events, trace=None):
    # Internal carrier stub fails before reading. Only a read is retried.
    for attempt in range(3):
        started = time.perf_counter()
        try:
            if chaos and request.order_id == TRANSIENT and attempt < 2:
                httpx.Response(
                    503, request=httpx.Request("GET", "https://carrier.invalid/lookup")
                ).raise_for_status()
            result = order_lookup(c, desk, request)
            events.append("Order lookup recovered" if attempt else "Order lookup")
            return result
        except httpx.HTTPStatusError as err:
            if err.response.status_code != 503 or attempt == 2:
                raise
            delay = 0.1 * (2**attempt)
            events.append(f"HTTP 503 · retry {attempt + 1} in {round(delay * 1000)} ms")
            time.sleep(delay)
            if trace is not None:
                step(
                    trace,
                    "Backoff",
                    started,
                    {
                        "attempt": attempt + 1,
                        "status": 503,
                        "simulated": chaos and request.order_id == TRANSIENT,
                    },
                    {"delay_ms": round(delay * 1000)},
                )


def snapshot(o, d):
    return json.dumps(
        {
            "order": o.model_dump(exclude={"customer_notes"}),
            "decision": d.model_dump(),
            "evidence": evidence(d.refs),
        },
        sort_keys=True,
    )


def propose(c, desk, chat, o, d, action, chaos):
    key = str(uuid4())
    c.execute(
        """INSERT INTO operations(key,desk,chat,id,amount,action,snapshot,chaos,created,state,events)
       VALUES(?,?,?,?,?,?,?,?,?,'Pending','[]')""",
        (key, desk, chat, o.id, d.amount, action, snapshot(o, d), int(chaos), now()),
    )
    record(c, desk, f"{o.id} · Approval requested", chat)
    return key


def operation(c, desk, key, *, lock=False):
    suffix = " FOR UPDATE" if lock and hasattr(c, "conn") else ""
    op = c.execute(
        "SELECT * FROM operations WHERE desk=? AND key=?" + suffix, (desk, key)
    ).fetchone()
    if not op:
        raise HTTPException(404, "Proposal not found in this ledger.")
    return op


def public(op):
    snap = json.loads(op["snapshot"])
    return Outcome(
        paid=snap["order"]["paid"],
        key=op["key"],
        chat=op["chat"],
        order_id=op["id"],
        customer=snap["order"]["customer"],
        amount=op["amount"],
        action=op["action"],
        state=op["state"],
        events=json.loads(op["events"]),
        decision=snap["decision"],
        citations=snap["evidence"],
        chaos=bool(op["chaos"]),
    ).model_dump()


def move(c, op, state, detail):
    events = json.loads(op["events"]) + [detail]
    c.execute(
        "UPDATE operations SET state=?, events=? WHERE key=?",
        (state, json.dumps(events), op["key"]),
    )
    record(c, op["desk"], f"{op['id']} · {state}", op["chat"])
    return operation(c, op["desk"], op["key"])


def receipt(c, op):
    return c.execute(
        "SELECT 1 FROM refunds WHERE desk=? AND id=? AND receipt=? AND amount=?",
        (op["desk"], op["id"], op["key"], op["amount"]),
    ).fetchone()


def recover_one(c, op, declined=False):
    if receipt(c, op):
        return move(
            c,
            op,
            "Reconciled",
            "Verified the posted refund by its original key. No second charge was issued.",
        )
    if declined and op["state"] == "Shipment cancelled":
        restored = c.execute(
            "UPDATE shipments SET status='Preparing' WHERE desk=? AND id=? AND status='Cancelled'",
            (op["desk"], op["id"]),
        )
        if restored.rowcount != 1:
            return move(
                c,
                op,
                "Escalated",
                "Payment declined. Dispatch restoration failed. Manual review required.",
            )
        return move(
            c,
            op,
            "Compensated",
            "Payment declined. Dispatch restored. No refund posted.",
        )
    return move(
        c,
        op,
        "Escalated",
        "Settlement could not be verified. Further payment is blocked pending human review.",
    )


def recover(grace_seconds=0):
    with db(True) as c:
        expiry = (datetime.now(UTC) - timedelta(minutes=30)).isoformat()
        c.execute(
            "UPDATE operations SET state='Expired', events=? WHERE state='Pending' AND created<?",
            (json.dumps(["Review window expired. Request a fresh check."]), expiry),
        )
        cutoff = (datetime.now(UTC) - timedelta(seconds=grace_seconds)).isoformat()
        lock = " FOR UPDATE" if hasattr(c, "conn") else ""
        for op in c.execute(
            "SELECT * FROM operations WHERE state IN (?,?,?) AND approved<=?" + lock,
            (*IN_FLIGHT, cutoff),
        ).fetchall():
            recover_one(c, op)


class Declined(Exception):
    """Confirmed provider rejection, safe to restore an unsent shipment."""


def post_credit(c, op):
    c.execute(
        "INSERT INTO refunds VALUES(?,?,?,?,?,?)",
        (op["desk"], op["id"], op["amount"], now(), op["key"], "OpsLedger"),
    )


def refund_executor(desk: str, req: Execute) -> dict:
    started = time.perf_counter()
    result = _settle(desk, req)
    # A replay may land between the shipment and settlement commits. Wait
    # briefly outside the transaction, without issuing another payment.
    if result["state"] in IN_FLIGHT:
        for delay in (0.03, 0.08, 0.16, 0.32):
            time.sleep(delay)
            with db() as c:
                result = public(operation(c, desk, req.key))
            if result["state"] not in IN_FLIGHT:
                break
    trace = []
    step(
        trace,
        "refund_executor",
        started,
        req.model_dump(exclude={"key"}),
        {"state": result["state"], "events": result["events"]},
    )
    trace[0]["request_id"] = str(uuid4())
    with db(True) as c:
        c.execute(
            "INSERT INTO execution_steps(desk,operation,detail) VALUES(?,?,?)",
            (desk, req.key, json.dumps(trace[0])),
        )
    return result


def _settle(desk: str, req: Execute) -> dict:
    # Approval and the shipment transition are one atomic unit. A committed
    # cancellation survives failure of the independent settlement transaction.
    with db(True) as c:
        if hasattr(c, "conn"):
            # Serialize competing approvals without blocking FK KEY SHARE
            # acquired by the receipt insert in the settlement transaction.
            c.execute(
                "SELECT id FROM orders WHERE desk=? AND id=? FOR NO KEY UPDATE",
                (desk, req.order_id),
            )
            c.execute(
                "SELECT key FROM operations WHERE desk=? AND key=? FOR UPDATE",
                (desk, req.key),
            )
        op = operation(c, desk, req.key)
        if (op["id"], op["amount"], op["action"]) != (
            req.order_id,
            req.amount,
            req.action,
        ):
            raise HTTPException(409, "The proposed transaction has changed.")
        if op["state"] != "Pending":
            return public(op)
        if not req.approve:
            return public(
                move(c, op, "Declined", "Request declined. No business changes made.")
            )
        o = order_lookup(c, desk, Lookup(order_id=req.order_id))
        d = analyze(o, req.action)
        busy = c.execute(
            "SELECT 1 FROM operations WHERE desk=? AND id=? AND state IN (?,?,?,'Escalated')",
            (desk, o.id, *IN_FLIGHT),
        ).fetchone()
        stale = datetime.fromisoformat(op["created"]) + timedelta(
            minutes=30
        ) < datetime.now(UTC)
        if busy or stale or not d.eligible or snapshot(o, d) != op["snapshot"]:
            return public(
                move(
                    c,
                    op,
                    "Expired",
                    "The approval expired or order details changed. Request a fresh check.",
                )
            )
        c.execute("UPDATE operations SET approved=? WHERE key=?", (now(), req.key))
        op = move(
            c, op, "Approved", "Human approval recorded. Eligibility verified again."
        )
        if req.action == "cancel":
            changed = c.execute(
                "UPDATE shipments SET status='Cancelled' WHERE desk=? AND id=? AND status='Preparing'",
                (desk, o.id),
            )
            if changed.rowcount != 1:
                return public(
                    move(
                        c,
                        op,
                        "Escalated",
                        "Shipment cancellation could not be verified. No payment attempted. Manual review required.",
                    )
                )
            op = move(
                c, op, "Shipment cancelled", "Shipment cancelled. Refund pending."
            )
    try:
        with db(True) as c:
            op = operation(c, desk, req.key, lock=True)
            if op["state"] not in IN_FLIGHT:
                return public(op)
            # Rehydrate the pre-cancellation state for this exact authorized operation.
            latest = order_lookup(c, desk, Lookup(order_id=req.order_id))
            if op["state"] == "Shipment cancelled":
                if latest.status != "Cancelled":
                    return public(
                        move(
                            c,
                            op,
                            "Escalated",
                            "Shipment changed after cancellation. No payment attempted. Manual review required.",
                        )
                    )
                latest = latest.model_copy(update={"status": "Preparing"})
            check = analyze(latest, req.action)
            if not check.eligible or snapshot(latest, check) != op["snapshot"]:
                raise Declined()
            post_credit(c, op)
            if not (op["chaos"] and op["id"] == TIMEOUT):
                return public(move(c, op, "Completed", "Refund posted to the ledger."))
        # The provider committed, but the reply was lost.
        raise TimeoutError()
    except (TimeoutError, Declined) as failure:
        with db(True) as c:
            op = operation(c, desk, req.key, lock=True)
            if op["state"] not in IN_FLIGHT:
                return public(op)
            if isinstance(failure, TimeoutError):
                op = move(
                    c,
                    op,
                    "Timed out",
                    (
                        "Simulated timeout. "
                        if op["chaos"] and op["id"] == TIMEOUT
                        else ""
                    )
                    + "Refund response timed out. Checking the original key.",
                )
            return public(recover_one(c, op, isinstance(failure, Declined)))
