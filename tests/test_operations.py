from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi import HTTPException

from app import operations as op
from app.db import db, now
from app.domain import Lookup


def propose(i=3):
    with db(True) as c:
        c.execute(
            "INSERT INTO conversations(desk,chat,title,updated) VALUES('test','ticket','Ticket',?)",
            (now(),),
        )
        o = op.order_lookup(c, "test", Lookup(order_id=f"PL-{1000 + i}"))
        action = "cancel" if i == 3 else "refund"
        d = op.analyze(o, action)
        key = op.propose(c, "test", "ticket", o, d, action, True)
        return op.Execute(
            key=key, order_id=o.id, amount=d.amount, action=action, approve=True
        )


def test_concurrent():
    req = propose()
    with ThreadPoolExecutor(6) as pool:
        responses = list(pool.map(lambda _: op.refund_executor("test", req), range(8)))
        assert all(r == responses[0] and r["state"] == "Reconciled" for r in responses)
    with db() as c:
        assert op.operation(c, "test", req.key)["state"] == "Reconciled"
        assert (
            c.execute(
                "SELECT count(*) FROM refunds WHERE receipt=?", (req.key,)
            ).fetchone()[0]
            == 1
        )


def test_approval():
    req = propose(2)
    with pytest.raises(HTTPException):
        op.refund_executor("fake", req)
    with pytest.raises(HTTPException):
        op.refund_executor("test", req.model_copy(update={"amount": 1}))
    assert (
        op.refund_executor("test", req.model_copy(update={"approve": False}))["state"]
        == "Declined"
    )
    assert op.refund_executor("test", req)["state"] == "Declined"


def test_recheck():
    req = propose()
    with db(True) as c:
        c.execute("UPDATE orders SET hold=1 WHERE id='PL-1003'")
    assert op.refund_executor("test", req)["state"] == "Expired"


@pytest.mark.parametrize(
    "error,state,status",
    [
        (op.Declined, "Compensated", "Preparing"),
        (TimeoutError, "Escalated", "Cancelled"),
    ],
)
def test_compensate(monkeypatch, error, state, status):
    req = propose()

    def fail(*a):
        raise error()

    monkeypatch.setattr(op, "post_credit", fail)
    assert op.refund_executor("test", req)["state"] == state
    with db() as c:
        assert (
            c.execute(
                "SELECT status FROM shipments WHERE id=?", (req.order_id,)
            ).fetchone()[0]
            == status
        )
        assert not c.execute(
            "SELECT 1 FROM refunds WHERE id=?", (req.order_id,)
        ).fetchone()


def test_crash_between_steps_is_recovered(monkeypatch):
    req = propose()

    def crash(*a):
        raise RuntimeError("process interrupted")

    monkeypatch.setattr(op, "post_credit", crash)
    with pytest.raises(RuntimeError):
        op.refund_executor("test", req)
    op.recover()
    assert op.refund_executor("test", req)["state"] == "Escalated"
    with db() as c:
        assert (
            c.execute(
                "SELECT status FROM shipments WHERE id=?", (req.order_id,)
            ).fetchone()[0]
            == "Cancelled"
        )
        assert not c.execute(
            "SELECT * FROM refunds WHERE receipt=?", (req.key,)
        ).fetchone()


def test_two_proposals_one_order():
    req = propose(2)
    with db(True) as c:
        o = op.order_lookup(c, "test", Lookup(order_id=req.order_id))
        key = op.propose(
            c, "test", "ticket", o, op.analyze(o, "refund"), "refund", False
        )
    with ThreadPoolExecutor(2) as pool:
        states = list(
            pool.map(
                lambda r: op.refund_executor("test", r)["state"],
                [req, req.model_copy(update={"key": key})],
            )
        )
    assert sorted(states) == ["Completed", "Expired"]
    with db() as c:
        rows = c.execute(
            "SELECT amount,receipt FROM refunds WHERE desk=? AND id=?",
            ("test", req.order_id),
        ).fetchall()
        assert len(rows) == 1 and rows[0]["amount"] == req.amount == 6850
        assert rows[0]["receipt"] in (req.key, key)


def test_expired_request_cannot_post():
    req = propose()
    with db(True) as c:
        c.execute(
            "UPDATE operations SET created=? WHERE key=?",
            ("2000-01-01T00:00:00+00:00", req.key),
        )
    assert op.refund_executor("test", req)["state"] == "Expired"
    with db() as c:
        assert not c.execute(
            "SELECT * FROM refunds WHERE receipt=?", (req.key,)
        ).fetchone()
        assert (
            c.execute(
                "SELECT status FROM shipments WHERE id=?", (req.order_id,)
            ).fetchone()[0]
            == "Preparing"
        )


def test_cancel_without_shipment_transition_blocks_payment():
    req = propose()
    with db(True) as c:
        c.execute("""CREATE TRIGGER prevent_cancel BEFORE UPDATE ON shipments
                     WHEN NEW.status='Cancelled' BEGIN SELECT RAISE(IGNORE); END""")
    result = op.refund_executor("test", req)
    with db() as c:
        assert (
            c.execute(
                "SELECT status FROM shipments WHERE id=?", (req.order_id,)
            ).fetchone()[0]
            == "Preparing"
        )
        assert not c.execute(
            "SELECT 1 FROM refunds WHERE id=?", (req.order_id,)
        ).fetchone()
    assert result["state"] == "Escalated"


def test_approval_waits_for_concurrent_hold():
    from threading import Event

    req = propose(2)
    started = Event()

    def approve():
        started.set()
        return op.refund_executor("test", req)

    with ThreadPoolExecutor(1) as pool:
        with db(True) as c:
            c.execute("UPDATE orders SET hold=1 WHERE id=?", (req.order_id,))
            submitted = pool.submit(approve)
            assert started.wait(5)
        assert submitted.result(timeout=15)["state"] == "Expired"
    with db() as c:
        assert not c.execute(
            "SELECT 1 FROM refunds WHERE id=?", (req.order_id,)
        ).fetchone()
