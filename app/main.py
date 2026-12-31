from uuid import UUID
import hashlib
import json
import logging
import os
import secrets
import time
from threading import Lock

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import agent, model, operations, evaluations
from app.db import ORDER_SQL, ROOT, database_url, db, init, seed
from app.domain import Order
from app.policy import integrity_ok

app = FastAPI(title="PROOFLINE OpsLedger", version="1.0")
_lock = Lock()
_ready = False
logger = logging.getLogger("opsledger")


def ensure_db():
    global _ready
    with _lock:
        if not _ready:
            if os.getenv("VERCEL") and not database_url():
                raise HTTPException(
                    503,
                    "Database setup is incomplete. Set DATABASE_URL in Vercel and redeploy.",
                )
            try:
                init()
                operations.recover(120 if database_url() else 0)
            except Exception as exc:
                ref = secrets.token_hex(5)
                code = getattr(exc, "sqlstate", None)
                logger.error(
                    "Ledger startup %s failed (%s, SQLSTATE %s)",
                    ref,
                    type(exc).__name__,
                    code,
                )
                raise HTTPException(
                    503,
                    f"Couldn’t initialize the ledger. Check the database connection and permissions. Reference {ref}.",
                ) from None
            _ready = True


def embedded_preview():
    return os.getenv("EMBEDDED_PREVIEW") == "1" and not os.getenv("VERCEL")


@app.middleware("http")
async def boundaries(request: Request, call_next):
    if request.method == "POST" and (
        request.headers.get("x-opsledger") != "1"
        or request.headers.get("sec-fetch-site") == "cross-site"
    ):
        return JSONResponse({"detail": "Same-origin operator request required."}, 403)
    # Request-local token. It can only be sent to the fixed Vercel endpoint.
    token = model.oidc.set(
        request.headers.get("x-vercel-oidc-token", "")
        if os.getenv("VERCEL") == "1"
        else ""
    )
    incident = secrets.token_hex(12)
    try:
        response = await call_next(request)
    except Exception as exc:
        # Keep provider and database exception messages out of public responses.
        logger.error(
            "Request %s failed on %s (%s)",
            incident,
            request.url.path,
            type(exc).__name__,
        )
        response = JSONResponse(
            {"detail": f"Request failed. Check server logs for reference {incident}."},
            status_code=500,
        )
    finally:
        model.oidc.reset(token)
    response.headers["X-Request-ID"] = incident
    if response.status_code >= 400:
        logger.warning(
            "Request %s %s status %d", incident, request.method, response.status_code
        )
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'",
        }
    )
    if embedded_preview():
        # Parent may be a native webview. Partition its private demo cookie.
        response.headers["Content-Security-Policy"] = response.headers[
            "Content-Security-Policy"
        ].replace("frame-ancestors 'none'; ", "")
    if request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    return response


def operator(request: Request):
    ensure_db()
    token = request.cookies.get("pl_desk", "")
    if not token:
        raise HTTPException(401, "Open the workspace first.")
    desk = hashlib.sha256(token.encode()).hexdigest()
    with db() as c:
        if not c.execute("SELECT 1 FROM desks WHERE id=?", (desk,)).fetchone():
            raise HTTPException(401, "Session expired. Reload the workspace.")
    return desk


def limit(request):
    ip = (
        request.headers.get("x-vercel-forwarded-for")
        if os.getenv("VERCEL")
        else request.client.host
    )
    ensure_db()
    client = hashlib.sha256((ip or "unknown").encode()).hexdigest()
    minute = int(time.time()) // 60
    with db(True) as c:
        c.execute("DELETE FROM request_windows WHERE window_start < ?", (minute - 1,))
        result = c.execute(
            """
            INSERT INTO request_windows(client_hash,window_start,hits) VALUES(?,?,1)
            ON CONFLICT(client_hash) DO UPDATE SET
              hits=CASE WHEN request_windows.window_start < excluded.window_start THEN 1
                   ELSE request_windows.hits + 1 END,
              window_start=excluded.window_start
            WHERE request_windows.window_start < excluded.window_start OR request_windows.hits < 30
            RETURNING hits
        """,
            (client, minute),
        ).fetchone()
    if result is None:
        raise HTTPException(
            429,
            "Too many requests. Please try again in one minute.",
            headers={"Retry-After": str(60 - int(time.time()) % 60)},
        )


@app.post("/api/session")
def session(request: Request, response: Response):
    limit(request)
    ensure_db()
    if request.cookies.get("pl_desk"):
        try:
            operator(request)
            return {"session": "resumed"}
        except HTTPException:
            pass
    token = secrets.token_urlsafe(32)
    with db(True) as c:
        seed(c, hashlib.sha256(token.encode()).hexdigest())
    partitioned = embedded_preview() and (
        request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto") == "https"
        or request.headers.get("sec-fetch-dest") == "empty"
    )
    response.set_cookie(
        "pl_desk",
        token,
        httponly=True,
        samesite="none" if partitioned else "strict",
        secure=partitioned
        or bool(os.getenv("VERCEL"))
        or os.getenv("COOKIE_SECURE") == "true",
        max_age=86400 * 30,
    )
    if partitioned:
        response.headers["set-cookie"] += "; Partitioned"
    return {"session": "created"}


def ledger_row(order):
    row = order.model_dump()
    action = "cancel" if order.status == "Preparing" else "refund"
    decision = operations.analyze(order, action)
    row["eligibility"] = (
        ("Eligible to cancel" if action == "cancel" else "Eligible")
        if decision.eligible
        else decision.rule
    )
    return row


@app.get("/api/state")
def state(desk=Depends(operator)):
    # Recover orphaned operations even on warm serverless instances.
    operations.recover(120)
    report = ROOT / "reports/latest.json"
    with db(True) as c:
        evaluations.expire(c)
    with db() as c:
        last = c.execute(
            "SELECT * FROM evaluation_runs WHERE desk=? ORDER BY started DESC LIMIT 1",
            (desk,),
        ).fetchone()
        orders = [
            ledger_row(Order(**{k: r[k] for k in Order.model_fields}))
            for r in c.execute(ORDER_SQL + " ORDER BY o.id", (desk,))
        ]
        ops = [
            operations.public(op)
            for op in c.execute(
                "SELECT * FROM operations WHERE desk=? ORDER BY created DESC", (desk,)
            )
        ]
        by_key = {op["key"]: op for op in ops}
        for row in c.execute(
            "SELECT operation,detail FROM execution_steps WHERE desk=? ORDER BY seq",
            (desk,),
        ):
            by_key[row["operation"]].setdefault("trace", []).append(
                json.loads(row["detail"])
            )
        activity = [
            dict(r)
            for r in c.execute(
                "SELECT at,label,chat FROM activity WHERE desk=? ORDER BY seq DESC LIMIT 20",
                (desk,),
            )
        ]
        reviews = [
            dict(row)
            for row in c.execute(
                """SELECT chat, label, at FROM activity
                   WHERE desk=? AND (label LIKE ? OR label LIKE ?)
                   ORDER BY seq DESC""",
                (desk, "Human review requested%", "% · Escalated"),
            )
        ]
        chats = [
            dict(r)
            for r in c.execute(
                "SELECT chat,title,current_id,updated FROM conversations WHERE desk=? ORDER BY updated DESC",
                (desk,),
            )
        ]
    return dict(
        orders=orders,
        operations=ops,
        activity=activity,
        chats=chats,
        reviews=reviews,
        latest=evaluations.report(last, False) if last else None,
        report=json.loads(report.read_text()) if report.exists() else None,
        provider=evaluations.provider(),
        model=model.config()[1],
        status="Configured" if model.config()[2] else "Rules only",
        database="PostgreSQL" if database_url() else "SQLite",
        policy_integrity=integrity_ok(),
    )


@app.get("/api/chats/{chat}")
def history(chat: str, desk=Depends(operator)):
    with db() as c:
        agent.conversation(c, desk, chat)
        return agent.messages(c, desk, chat)


@app.post("/api/chat")
def chat(request: Request, body: agent.Turn, desk=Depends(operator)):
    limit(request)
    try:
        result = agent.run(desk, body)
        return result
    except model.Unavailable:
        raise HTTPException(
            503,
            "The model is unavailable. No action was taken. Check the server credentials or retry later.",
        ) from None


@app.post("/api/approval", response_model=operations.Outcome)
def approve(body: operations.Execute, desk=Depends(operator)):
    return operations.refund_executor(desk, body)


@app.get("/api/evaluations")
def runs(run: UUID | None = None, desk=Depends(operator)):
    return evaluations.history(desk, run)


@app.post("/api/evaluations")
def begin(request: Request, desk=Depends(operator)):
    limit(request)
    return evaluations.start(desk)


@app.post("/api/evaluation-step")
def advance(body: evaluations.Advance, desk=Depends(operator)):
    return evaluations.advance(desk, body)


@app.get("/api/health")
def health():
    ensure_db()
    return {
        "database": "ready",
        "model_configured": bool(model.config()[2]),
        "policy_integrity": integrity_ok(),
        "revision": os.getenv("VERCEL_GIT_COMMIT_SHA") or None,
    }


if (ROOT / "dist").is_dir():
    app.mount("/assets", StaticFiles(directory=ROOT / "dist/assets"))

    @app.get("/")
    @app.get("/workspace")
    def site():
        return FileResponse(ROOT / "dist/index.html")
