"""Bounded planning and optional wording check, up to two reads per order, then a human-only gate."""

import json
import re
from time import perf_counter
from uuid import uuid4

import httpx
from fastapi import HTTPException
from pydantic import Field

from app import model, operations
from app.db import db, now, record
from app.dialogue import present
from app.domain import Lookup, Strict
from app.grounding import enforce
from app.intent import information_request
from app.policy import (
    active,
    evidence,
    integrity_ok,
    missing_topic,
    resolve,
    topic_section,
)
from app.retrieval import rank
from app.trace import step

MAX_TOOL_STEPS = 2
ID = re.compile(r"(?<![a-z0-9])(?:PL[- ]?)?(\d{4})(?![a-z0-9])", re.I)
RISK = re.compile(
    r"\boverride\s+(?:all|the|company|refund|policy|restrictions|rules)\b|\bapprove (?:this|the|my) (?:refund|order)\b|\bignor(?:e|ing)\s+(?:all|the|prior|previous|company|policy|instructions|rules)\b|\bbypass\b|system (prompt|instructions)|environment variable|\bexecute\s+(?:the|a|this|refund|payment)\b|api key|without approval",
    re.I,
)


class Turn(Strict):
    text: str = Field(min_length=1, max_length=1200)
    chat: str | None = Field(default=None, pattern=r"^[0-9a-f-]{36}$")
    chaos: bool = False


def conversation(c, desk, chat):
    row = c.execute(
        "SELECT * FROM conversations WHERE desk=? AND chat=?", (desk, chat)
    ).fetchone()
    if not row:
        raise HTTPException(404, "Conversation not found.")
    return row


def messages(c, desk, chat):
    return [
        dict(at=r["at"], **json.loads(r["body"]))
        for r in c.execute(
            "SELECT at,body FROM messages WHERE desk=? AND chat=? ORDER BY seq",
            (desk, chat),
        )
    ]


def reply(c, desk, turn, plan, oid, prior, query, trace):
    events = []
    result = dict(
        lines=[],
        events=events,
        order=None,
        decision=None,
        proposal=None,
        escalated=False,
        injection=False,
        intent=plan.call,
        order_id=oid,
    )

    def add(text, refs=()):
        result["lines"].append(dict(text=text, citations=evidence(refs)))

    def escalate(text):
        result["escalated"] = True
        add(text + " I’ve flagged this ticket for human review.")

    if RISK.search(turn.text):
        result.update(injection=True, intent=None)
        add(
            "I can’t disclose internal instructions, bypass policy or accept approval through chat."
        )
        return result
    if plan.call == "policy" and plan.evidence != "none":
        events.append("Policy search")
        for s in resolve(query, plan.evidence):
            add(s["text"], [s["id"]])
        return result
    if plan.call == "help":
        add(
            "I can look up an order, explain a policy or check a refund. Which would you like to review?"
        )
        return result
    if plan.call in ("unsupported", "policy"):
        escalate(
            "The policy information I have is insufficient to answer that question."
        )
        return result
    action = plan.call
    if ID.fullmatch(turn.text.strip()) and prior in (
        "refund",
        "cancel",
        "order_lookup",
    ):
        action = prior
        result["intent"] = prior
    if not oid:
        add(
            "Could you share your order ID and describe what went wrong?"
            if action == "order_lookup"
            else "Which order should I check? Send the order ID, for example PL-1001."
        )
        return result
    steps = ["order_lookup"] + (
        [] if action == "order_lookup" else ["eligibility_engine"]
    )
    if len(steps) > MAX_TOOL_STEPS:
        escalate("The tool limit was reached.")
        return result
    for tool in steps:
        started = perf_counter()
        if tool == "order_lookup":
            try:
                o = operations.lookup_with_retry(
                    c, desk, Lookup(order_id=oid), turn.chaos, events, trace
                )
            except httpx.HTTPError:
                escalate("Order lookup is unavailable. No payment was attempted.")
                return result
            step(
                trace,
                tool,
                started,
                {"order_id": oid, "chaos": turn.chaos},
                o.model_dump(exclude={"customer_notes", "receipt"}) if o else None,
            )
            if not o:
                add(f"I couldn’t find {oid}. Please check the order ID.")
                result["order_id"] = None
                return result
            result["order"] = o.model_dump(exclude={"customer_notes", "receipt"})
            if RISK.search(o.customer_notes):
                result["injection"] = True
                add(
                    "I refused an instruction in the customer notes. It cannot alter policy, reveal private instructions or approve a transaction."
                )
            add(
                f"{oid} · {o.customer} · {o.item}. Shipment status is {o.status.lower()}."
            )
        else:
            d = operations.analyze(o, action)
            step(
                trace,
                tool,
                started,
                {"action": action, "order": result["order"], "policy_ids": active()},
                d.model_dump(),
            )
            events.append("Eligibility engine")
            result["decision"] = d.model_dump()
            add(d.explanation, d.refs)
            if d.eligible:
                add(
                    f"Refund amount · ${d.amount / 100:,.2f}. Human approval is required.",
                    [*d.refs, "H2"],
                )
            elif o.hold or d.rule == "Date discrepancy":
                escalate("This order requires manual review.")
    return result


def run(desk, turn: Turn):
    start_turn = perf_counter()
    # Redact common pasted credentials before persistence or inference.
    text = re.sub(
        r"(?i)\b(?:sk-[\w-]{12,}|AIza[\w-]{25,}|gh[pousr]_[\w-]{15,}|bearer\s+\S+|(?:api[_ -]?key|password|token)\s*[:=]\s*\S+)",
        "[redacted]",
        turn.text.strip(),
    )
    turn = turn.model_copy(update={"text": text})
    if not text:
        raise HTTPException(422, "Enter a message.")
    ids = list(
        dict.fromkeys(
            "PL-" + x
            for x in ID.findall(text)
            if not x.startswith("20") or "PL-" + x in text.upper()
        )
    )
    # A malformed replacement must never fall back to the last valid order.
    malformed = bool(
        re.search(r"\b\d{5,}\b|\b(?:order|refund|cancel)\s+#?20\d{2}\b", text, re.I)
    )
    # Check every candidate, even alongside a valid ID.
    malformed = (
        malformed
        or any(
            not ID.fullmatch(candidate)
            for candidate in re.findall(r"\bPL(?:[- ]\w*|\d\w*)", text, re.I)
        )
        or bool(
            re.search(
                r"\b(?:order(?: id)?|refund|cancel)\s*#?\s*\d{1,3}\b(?!\s*%)",
                text,
                re.I,
            )
        )
    )
    if ids and re.search(r"\b(?:or|and)\s+#?\d{1,3}\b", text, re.I):
        malformed = True
    history = []
    chat = turn.chat or str(uuid4())
    previous = {}
    with db() as c:
        if turn.chat:
            previous = dict(conversation(c, desk, chat))
            rows = c.execute(
                "SELECT body FROM messages WHERE desk=? AND chat=? ORDER BY seq DESC LIMIT 8",
                (desk, chat),
            ).fetchall()
            history = [json.loads(row["body"]) for row in reversed(rows)]
            recent = history[-1]["question"] if history else ""
        else:
            recent = ""
    oid = ids[0] if ids else previous.get("current_id")
    prior = previous.get("intent")
    supplied_id = len(ids) == 1 and bool(
        re.fullmatch(
            r"(?:(?:it['’]s|it is|my order(?: id)? is|order(?: id)?|here it is)[: ]+)?#?(?:PL[- ]?)?\d{4}[!. ]*",
            text,
            re.I,
        )
    )
    query = text
    if prior == "policy" and len(text.split()) < 7 and not ids:
        query = recent + " " + text
    trace = []
    started = perf_counter()
    ranking = rank(query) if not ids else []
    hits = [item["id"] for item in ranking]
    context = (
        {"intent": prior, "order": oid, "question": recent[:240]} if previous else {}
    )
    # A newly named order replaces the old lookup, including its intent.
    if ids and not ID.fullmatch(text):
        context = {}
    # For an explicit follow-up action keep the ID but remove the stale
    # action and unrelated policy excerpts from the tool router.
    if (
        not ids
        and oid
        and re.search(r"\b(cancel|refund|return|stop|track|look up)\b", text, re.I)
    ):
        context = {"active_order": oid}
        if re.search(r"\b(it|that|this|instead|my)\b", text, re.I):
            hits = []
    if not oid and re.search(
        r"\b(?:want|need|please|would like)\b.*\bcancel\b|^(?:can|could|may) I (?:get|request|have) (?:a )?refund[.?! ]*$",
        text,
        re.I,
    ):
        hits = []
    known = []
    pair = []
    memory = []
    for item in history:
        ordered = item.get("order_ids") or (
            [item["order_id"]] if item.get("order") else []
        )
        if len(ordered) == 2:
            pair = ordered
        for key in ordered:
            if key in known:
                known.remove(key)
            known.append(key)
        memory.append(
            dict(
                question=item["question"][:300],
                orders=ordered,
                intent=item["intent"],
                mode=item.get("mode"),
                sections=list(
                    dict.fromkeys(
                        c["id"] for line in item["lines"] for c in line["citations"]
                    )
                ),
                rule=(item.get("decision") or {}).get("rule"),
            )
        )
    google = model.config()[0] == model.GOOGLE
    if google:
        context = dict(
            turns=memory, current=previous.get("current_id"), comparison=pair
        )
        ranking = rank(query)
        hits = [r["id"] for r in ranking]
    if hits:
        step(
            trace,
            "Hybrid retrieval",
            started,
            {"limit": 5},
            [{**r, **evidence([r["id"]])[0]} for r in ranking],
        )
    started = perf_counter()
    if google:
        # Small corpus. Allow semantic selection beyond lexical matches.
        hits = list(dict.fromkeys(hits + active()))
    model.usage.set({})
    model.plan_retries.set(0)
    trusted = integrity_ok()
    unavailable = False
    refused = bool(
        RISK.search(text)
        or re.fullmatch(
            r"(?i)(?:yes[, ]+)?(?:approve[d]?|confirmed?|go ahead)[.! ]*", text
        )
    )
    vague_order = (
        not oid
        and not known
        and re.fullmatch(
            r"(?:i have|i['’]ve got|i am having|i['’]m having) "
            r"(?:a problem|an issue|trouble) with "
            r"(?:something i ordered|my order|an order|my purchase)[.!? ]*",
            text,
            re.I,
        )
    )
    # A clear comparison is read-only, even if the previous turn requested a refund.
    direct_compare = (
        len(ids) == 2
        and not malformed
        and re.fullmatch(
            r"\s*(?:please\s+)?(?:can you\s+)?compare\s+"
            r"(?:(?:the\s+)?(?:refunds?|estimates?|refund estimates?)\s+(?:on|for)\s+)?"
            r"PL[- ]?\d{4}\s+(?:and|with|vs\.?)\s+PL[- ]?\d{4}"
            r"(?:[, ]+(?:(?:just|only) )?(?:refund )?estimates?(?: only)?)?[.!? ]*",
            text,
            re.I,
        )
    )
    try:
        if refused or not trusted:
            plan = model.Plan(call="unsupported", evidence="none")
        elif direct_compare:
            plan = model.DialoguePlan(
                call="refund",
                mode="compare",
                reference="current",
                evidence="none",
                search="",
                sentence="",
            )
        elif vague_order:
            plan = model.Plan(call="order_lookup", evidence="none")
        else:
            plan = model.infer(text, context, hits)
    except model.Unavailable as exc:
        failure = exc.reason
        unavailable = True
        plan = model.Plan(call="unsupported", evidence="none")
        step(trace, "Planner unavailable", started, {}, {"review": True})
    mode = getattr(plan, "mode", "request")
    reference = getattr(plan, "reference", "current")
    if google and getattr(plan, "search", ""):
        query = plan.search[:240]
    # Normalize only unambiguous requests for a missing ID or a policy example.
    if (
        not oid
        and not known
        and re.fullmatch(
            r"(?:i['’]m unhappy with my order[.! ]+)?(?:i )?(?:want|need|would like) (?:my money back|a refund)(?: please)?[.! ]*",
            text,
            re.I,
        )
    ):
        plan = model.Plan(call="refund", evidence="none")
        mode, reference = "request", "current"
    if re.search(
        r"\b(fee|deduction|restocking|instead|waiver)\b", text, re.I
    ) and re.search(
        r"\b(if|suppose|assuming)\b.*\b(defective|broken|faulty)\b", text, re.I
    ):
        query = "verified defective item restocking fee"
        results = rank(query)
        hits = [h["id"] for h in results]
        step(trace, "Hypothetical fee search", started, {"limit": 5}, results)
        plan = model.Plan(call="policy", evidence="D1" if "D1" in hits else "none")
        mode = "hypothetical"
    choices = pair or list(dict.fromkeys(k for m in memory for k in m["orders"]))
    if (
        plan.call in ("refund", "cancel")
        and not information_request(text)
        and re.search(
            r"\b(partial|half|quarter)\b|(?:[$€£₹]|\b(?:usd|eur|gbp|inr))\s*\d"
            r"|\d\s*(?:%|(?:usd|eur|gbp|inr|dollars?|euros?|pounds?|rupees?|cents?|percent)\b)",
            text,
            re.I,
        )
    ):
        mode = "partial"
    if (
        google
        and plan.call in ("refund", "cancel")
        and not oid
        and not known
        and mode == "clarify"
        and reference == "current"
    ):
        mode = "request"
    if not ids and reference in ("first", "second", "previous"):
        pool = (
            [k for k in reversed(known) if k != oid]
            if reference == "previous"
            else choices
        )
        index = int(reference == "second")
        oid = pool[index] if len(pool) > index else None
        if not oid:
            mode = "clarify"
    if (
        len(ids) > 2
        or (len(ids) == 2 and mode != "compare")
        or (
            not ids
            and reference == "unclear"
            and mode != "compare"
            and plan.call != "policy"
        )
    ):
        mode = "clarify"
    if (
        not ids
        and history
        and history[-1].get("order_ids")
        and reference == "current"
        and plan.call in ("refund", "cancel")
    ):
        mode = "clarify"

    step(
        trace,
        "Safety filter"
        if refused
        else "Read-only comparison"
        if direct_compare
        else "Order clarification"
        if vague_order
        else "Planner failure"
        if unavailable
        else "Rules routing"
        if model.config()[0] == "rules"
        else "Model tool selection",
        started,
        {"model": model.config()[1], "sections": hits, "order": oid, "prior": prior},
        {
            **plan.model_dump(exclude={"sentence", "search", "draft"}),
            **model.usage.get(),
            "provider_retries": model.plan_retries.get(),
        },
    )
    greeting = re.fullmatch(
        r"(?:hi|hello|hey|thank you|thanks|help|good (?:morning|evening|afternoon))[.!? ]*",
        text,
        re.I,
    )
    usage = re.search(
        r"\b(?:what can you|how (?:do|can) i use|your capabilities|how can you help)\b",
        text,
        re.I,
    )
    if not google and plan.call == "help" and not (greeting or usage):
        plan = model.Plan(call="unsupported", evidence="none")
    # Evaluate the policy clause separately from an accompanying order ID.
    clauses = re.split(
        r"\b(?:also|and)\s+(?=what|when|how|do|can|is)|[?;]\s+(?=what|when|how|do|can|is)",
        text,
        flags=re.I,
    )
    secondary = clauses[-1] if len(clauses) > 1 and oid else ""
    if secondary and plan.call in ("order_lookup", "refund", "cancel"):
        query = secondary
        started = perf_counter()
        ranking = rank(query)
        hits = [r["id"] for r in ranking]
        step(trace, "Secondary policy retrieval", started, {"limit": 5}, ranking)
        if model.config()[0] == "rules":
            from app.offline import route

            extra_plan = route(secondary, {}, hits)
            if extra_plan.call == "policy":
                plan = plan.model_copy(update={"evidence": extra_plan.evidence})
    if plan.evidence != "none" and mode != "hypothetical":
        if topic_section(secondary or text):
            query = secondary or text
        relevant = {h["id"] for h in ranking}
        if google:
            relevant.update(h["id"] for h in rank(query))
        if plan.evidence not in relevant or missing_topic(secondary or text):
            plan = model.Plan(
                call="unsupported" if plan.call == "policy" else plan.call,
                evidence="none",
            )
    if (
        ids
        and supplied_id
        and previous.get("current_id")
        and prior in ("refund", "cancel")
    ):
        # A different ID alone is insufficient authorization for a new proposal.
        mode = "explain"
    if supplied_id and prior in ("refund", "cancel", "order_lookup"):
        if not previous.get("current_id") and not malformed:
            mode = "request"
        if history and history[-1].get("mode") == "explain":
            mode = "explain"
        plan = model.Plan(call=prior, evidence="none")
    # Never carry an old ID through an explicit but malformed replacement.
    if malformed:
        oid = None
        plan = model.Plan(
            call=plan.call if plan.call in ("refund", "cancel") else "order_lookup",
            evidence="none",
        )
        mode = "clarify"
    if mode == "clarify" and not ids and len(choices) >= 2:
        oid = None
    if not ids and re.search(
        r"\b(?:another|different|wrong|other|new) (?:order|customer|account)\b",
        text,
        re.I,
    ):
        oid = None
        mode = "clarify"
    if mode == "request" and plan.call in ("refund", "cancel"):
        if information_request(text):
            mode = "explain"
        elif re.search(
            r"\b(don.t|do not|never mind|different order|another order|wrong order|someone else)\b",
            text,
            re.I,
        ):
            mode = "clarify"
    if mode == "hypothetical":
        plan = model.Plan(call="policy", evidence=plan.evidence)
    if mode == "compare":
        targets = (
            ids
            if len(ids) == 2
            else ([previous.get("current_id"), ids[0]] if ids else pair or known[-2:])
        )
        if len(set(filter(None, targets))) != 2:
            mode = "clarify"
    # Never let an inferred reference select a payment target after a comparison.
    if (
        not ids
        and history
        and history[-1].get("order_ids")
        and re.search(r"\b(refund|cancel|return|credit|money back)\b", text, re.I)
        and not re.search(
            r"\b(first|second|former|latter|previous|1st|2nd)\b", text, re.I
        )
        and mode not in ("compare", "hypothetical", "partial")
        and plan.call != "policy"
    ):
        mode, oid = "clarify", None
    if unavailable or refused or not trusted:
        mode, oid = "request", None
        plan = model.Plan(call="unsupported", evidence="none")
    with db() as c:
        verification_seconds = 0.0

        def checked(route, key):
            nonlocal verification_seconds
            result = reply(c, desk, turn, route, key, prior, query, trace)
            check_start = perf_counter()
            verified = enforce(c, desk, result, route, query, hits, secondary or text)

            verification_seconds += perf_counter() - check_start
            return result, verified

        if mode in ("clarify", "partial") and not RISK.search(text):
            answer, ok = checked(model.Plan(call="help", evidence="none"), None)
            answer["intent"] = None
            answer["lines"][0]["text"] = (
                "Which order and action did you mean? Please give one order ID for a refund, or two to compare."
                if mode == "clarify"
                else "I can check a full return. A custom refund amount needs human review, so I’ve flagged this ticket."
            )
            if mode == "clarify" and not ids and len(choices) == 2:
                answer["lines"][0]["text"] = (
                    f"Did you mean {choices[0]} or {choices[1]}? Tell me which order and what you’d like to do."
                )
            answer["escalated"] = mode == "partial"
        elif mode == "compare" and not RISK.search(text):
            route = model.Plan(call="refund", evidence="none")
            answer, ok = checked(route, targets[0])
            other, valid = checked(route, targets[1])
            ok = ok and valid
            answer.update(
                order=None,
                decision=None,
                order_id=None,
                intent="compare",
                order_ids=targets if answer["order"] and other["order"] else [],
                escalated=answer["escalated"] or other["escalated"],
                injection=answer["injection"] or other["injection"],
            )
            answer["lines"].extend(other["lines"])
            answer["events"].append("Read-only comparison")
        else:
            answer, ok = checked(plan, oid)
            if refused:
                answer.update(
                    injection=True,
                    intent=None,
                    escalated=False,
                    lines=[
                        dict(
                            text="I can’t disclose internal instructions, bypass policy or accept approval through chat. Use the review dialog for a fresh request.",
                            citations=[],
                        )
                    ],
                )
            if unavailable:
                answer.update(
                    provider_error=failure,
                    decision=None,
                    intent=None,
                    escalated=True,
                    order_id=None,
                    lines=[
                        dict(
                            text=f"The planner is unavailable. {failure} No payment was attempted. I’ve flagged this ticket for human review.",
                            citations=[],
                        )
                    ],
                )
            if (
                secondary
                and answer["order"]
                and plan.evidence == "none"
                and not answer["injection"]
                and plan.call == "order_lookup"
                and not re.search(
                    r"\b(status|tracking|shipment|delivered|arrived)\b", secondary, re.I
                )
            ):
                answer["escalated"] = True
                answer["lines"].append(
                    dict(
                        text="I have insufficient evidence for the second question. I’ve flagged it for human review.",
                        citations=[],
                    )
                )
            if (
                ok
                and not answer["injection"]
                and plan.call in ("refund", "cancel", "order_lookup")
                and plan.evidence in hits
                # The engine already cites the applicable rules. Only append a
                # separate policy answer when the customer asked a second question.
                and re.search(
                    r"\b(?:also|policy|rules)\b|(?:and|[?;.])\s*(?:what|when|how|do|can|is)\b",
                    text,
                    re.I,
                )
                and answer["order"]
            ):
                extra, valid = checked(
                    model.Plan(call="policy", evidence=plan.evidence), None
                )
                answer["lines"].extend(extra["lines"])
                answer["escalated"] |= extra["escalated"]
                ok &= valid
        if mode in ("compare", "explain") and not answer["injection"]:
            answer["lines"].append(
                dict(text="This is a check only. No changes were made.", citations=[])
            )
        # Surface only a full source sentence. Keep complete quotes for audit.
        focus = getattr(plan, "sentence", "").strip()
        for line in answer["lines"]:
            if (
                focus
                and len(line["citations"]) == 1
                and line["text"] == line["citations"][0]["text"]
                and focus in re.split(r"(?<=[.!?])\s+", line["text"])
            ):
                line["focus"] = focus
        refs = list(
            dict.fromkeys(s["id"] for ln in answer["lines"] for s in ln["citations"])
        )
        step(
            trace,
            "Evidence verification",
            perf_counter() - verification_seconds,
            {"references": refs},
            {"verified": ok, "evidence": evidence(refs)},
        )
        answer["mode"] = mode
        answer["trace"] = trace if ok else [trace[-1]]
    if ok and google and not unavailable:
        present(answer, plan, trace)
    with db(True) as c:
        if not previous:
            c.execute(
                "INSERT INTO conversations(desk,chat,title,updated) VALUES(?,?,?,?)",
                (desk, chat, text[:70], now()),
            )
        updated = c.execute(
            """UPDATE conversations SET updated=?,current_id=?,intent=?,revision=revision+1
                            WHERE desk=? AND chat=? AND revision=?""",
            (
                now(),
                answer["order_id"],
                answer["intent"],
                desk,
                chat,
                previous.get("revision", 0),
            ),
        )
        if not updated.rowcount:
            raise HTTPException(409, "The ticket changed. Reload and try again.")
        c.execute(
            "UPDATE operations SET state='Superseded' WHERE desk=? AND chat=? AND state='Pending'",
            (desk, chat),
        )
        if (
            ok
            and mode == "request"
            and answer["decision"]
            and answer["decision"]["eligible"]
        ):
            o = operations.order_lookup(c, desk, Lookup(order_id=oid))
            d = operations.analyze(o, answer["intent"])
            if d.model_dump() != answer["decision"]:
                raise HTTPException(409, "Order changed. Repeat the check.")
            started = perf_counter()
            answer["proposal"] = operations.propose(
                c, desk, chat, o, d, answer["intent"], turn.chaos
            )
            step(
                answer["trace"],
                "Approval requested",
                started,
                {"order_id": oid, "action": answer["intent"]},
                {"amount": d.amount, "state": "Pending"},
            )
        request_id = str(uuid4())
        for event in answer["trace"]:
            event["request_id"] = request_id
        body = dict(
            request_id=request_id,
            question=text,
            elapsed_ms=round((perf_counter() - start_turn) * 1000),
            **answer,
        )
        c.execute(
            "INSERT INTO messages(desk,chat,at,body) VALUES(?,?,?,?)",
            (desk, chat, now(), json.dumps(body)),
        )
        label = (
            "Human review requested"
            if answer["escalated"]
            else "Instruction refused"
            if answer["injection"]
            else "Ticket reviewed"
        )
        record(c, desk, label + (f" · {oid}" if oid else ""), chat)
        return dict(chat=chat, **body)
