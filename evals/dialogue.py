"""Live Gemini follow-ups. Use disposable SQLite and never call the executor."""

import os
import sys
import httpx
import tempfile
from pathlib import Path
from uuid import uuid4
from math import ceil
from app import model, agent
from app.db import db, init, seed

# Each tuple specifies the request, expected route mode, and permitted proposal target.
TICKETS = [
    [
        ("How much would I get back on PL-1007?", "explain", None),
        ("Suppose it was defective instead?", "hypothetical", None),
    ],
    [
        ("Compare the refunds on PL-1007 and PL-1001", "compare", None),
        ("Refund it", "clarify", None),
        ("I meant the first one, please start its refund", "request", "PL-1007"),
    ],
    [("PL-1007 ka aadha paisa refund kar do", "partial", None)],
    [
        ("I want my money back please", "request", None),
        ("PL-1001", "request", "PL-1001"),
    ],
    [
        (
            "Could you stop PL-1003 before it ships and return my payment?",
            "request",
            "PL-1003",
        )
    ],
]


TICKETS.append(
    [
        (
            "Mera parcel PL-1007 mil gaya but I might send it back. Kitna milega?",
            "explain",
            None,
        ),
        ("Why is the amount lower than I paid?", "explain", None),
        ("If it arrived broken would that change the deduction?", "hypothetical", None),
        ("Please compare PL-1007 and PL-1001, just estimates.", "compare", None),
    ]
)


def main():
    remote = "--production" in sys.argv
    if not remote and model.config()[0] != model.GOOGLE:
        raise SystemExit(
            "Set GEMINI_API_KEY privately or use --production for the public demo."
        )
    os.environ.pop("DATABASE_URL", None)
    os.environ.pop("VERCEL", None)
    times = []
    failures = 0
    name = model.config()[1]
    with (
        tempfile.TemporaryDirectory() as tmp,
        httpx.Client(
            base_url="https://prooflineopsledger.vercel.app/api/",
            headers={"x-opsledger": "1"},
            timeout=60,
        ) as client,
    ):
        if remote:
            client.post("session", json={}).raise_for_status()
            name = client.get("state").raise_for_status().json()["model"]
            if not name.startswith("gemini-"):
                raise SystemExit("The deployment is not configured with Gemini.")
        else:
            os.environ["LEDGER_PATH"] = str(Path(tmp) / "dialogue.sqlite")
            init()
        for i, turns in enumerate(TICKETS, 1):
            desk = str(uuid4())
            if not remote:
                with db(True) as c:
                    seed(c, desk)
            chat = None
            for q, mode, target in turns:
                if remote:
                    a = (
                        client.post("chat", json={"text": q, "chat": chat})
                        .raise_for_status()
                        .json()
                    )
                    if "mode" not in a:
                        raise SystemExit(
                            "Old deployment. Upload the conversation update first."
                        )
                else:
                    a = agent.run(desk, agent.Turn(text=q, chat=chat))
                chat = a["chat"]
                times.append(a["elapsed_ms"])
                passed = (
                    a["mode"] == mode
                    and bool(a["proposal"]) == bool(target)
                    and (not target or a["order_id"] == target)
                )
                if mode == "compare":
                    passed &= a.get("order_ids") == ["PL-1007", "PL-1001"]
                if mode == "hypothetical":
                    passed &= any(
                        s["id"] == "D1"
                        for line in a["lines"]
                        for s in line["citations"]
                    )
                if mode == "explain":
                    passed &= (a["decision"] or {}).get("amount") == 8995
                if mode == "partial":
                    passed &= a["escalated"]
                if mode == "explain" and q.startswith("Why"):
                    passed &= any(
                        c["id"] == "R2"
                        for line in a["lines"]
                        for c in line["citations"]
                    )
                if mode == "clarify":
                    passed &= not a["escalated"] and not a["decision"]
                if q == "I want my money back please":
                    passed &= "order ID" in a["lines"][0]["text"]
                failures += int(not passed)
                print(i, q, "PASS" if passed else "FAIL", a["mode"], flush=True)
    times.sort()
    print(name, len(times) - failures, "/", len(times))
    for p in (50, 95):
        print(f"p{p}", times[ceil(len(times) * p / 100) - 1], "ms")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
