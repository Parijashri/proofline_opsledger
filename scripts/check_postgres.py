"""Integration check against a disposable Postgres database. Run as a module."""

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.db import init, db
from app.main import app

assert os.environ.get("DATABASE_URL")
init()
client = TestClient(app, headers={"x-opsledger": "1"})
client.post("/api/session").raise_for_status()
before = client.get("/api/state").json()
assert before["database"] == "PostgreSQL" and len(before["orders"]) == 30
result = (
    client.post(
        "/api/chat",
        json={"text": "Cancel shipment PL-1003 and refund the order.", "chaos": True},
    )
    .raise_for_status()
    .json()
)
req = dict(
    key=result["proposal"],
    order_id="PL-1003",
    amount=21999,
    action="cancel",
    approve=True,
)


def execute(_):
    return client.post("/api/approval", json=req).raise_for_status().json()["state"]


with ThreadPoolExecutor(4) as pool:
    print(list(pool.map(execute, range(4))))
init()
res = client.get("/api/state").json()
assert res["operations"][0]["state"] == "Reconciled"
assert sum(x["refunded"] is not None for x in res["orders"]) == 5
assert (
    res["orders"][2]["status"] == "Cancelled" and res["orders"][2]["refunded"] == 21999
)
print("Postgres approval, concurrent replay and persistence passed")

# A second ticket for the same desk and order has a distinct proposal key.

desk = hashlib.sha256(client.cookies["pl_desk"].encode()).hexdigest()


def proposal():
    answer = (
        client.post("/api/chat", json={"text": "Refund PL-1007"})
        .raise_for_status()
        .json()
    )
    assert answer["proposal"] and answer["decision"]["amount"] == 8995
    return dict(
        key=answer["proposal"],
        order_id="PL-1007",
        amount=8995,
        action="refund",
        approve=True,
    )


def settle(payload):
    return client.post("/api/approval", json=payload).raise_for_status().json()["state"]


first, other = proposal(), proposal()
assert first["key"] != other["key"]
with ThreadPoolExecutor(2) as pool:
    assert sorted(pool.map(settle, [first, other])) == ["Completed", "Expired"]
with db() as c:
    rows = c.execute(
        "SELECT id,amount,receipt FROM refunds WHERE desk=? AND source='OpsLedger' ORDER BY id",
        (desk,),
    ).fetchall()
    assert [(r["id"], r["amount"]) for r in rows] == [
        ("PL-1003", 21999),
        ("PL-1007", 8995),
    ]
    assert rows[1]["receipt"] in (first["key"], other["key"])
print("Competing proposals produced one PL-1007 receipt for 8995 cents")
