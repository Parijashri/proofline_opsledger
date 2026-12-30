"""Integration check against a disposable Postgres database. Run as a module."""

import os
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.db import init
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
