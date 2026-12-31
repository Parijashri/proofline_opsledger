# HTTP API

The browser and API share an origin. Set Content-Type to application/json and X-OpsLedger to 1 for POST requests. Keep the HttpOnly pl_desk cookie returned by the session endpoint. The server derives the ledger from that cookie, never from a request field. Dollar values in API payloads are integer US cents.

| Method | Path | Behavior |
|---|---|---|
| GET | /api/health | Checks schema initialization and whether a credential is configured. No model invocation. |
| POST | /api/session | Send an empty object. Creates a seeded session or resumes the current one. |
| GET | /api/state | Returns orders with joined receipts, proposals, activity, review flags, ticket list, model configuration status, storage engine and the last evaluation report. |
| POST | /api/chat | Sends a turn. The returned chat identifier links subsequent turns. |
| GET | /api/chats/{chat} | Reads this ledger's transcript with inline evidence, refusal flags, events and proposal references. |
| POST | /api/approval | Confirms or declines a proposal. Matching retries return the stored state. |

A first turn can omit chat or use null.

```json
{"text":"Cancel shipment PL-1003 and refund the order.","chaos":true,"chat":null}
```

The response includes chat, order_id, lines with citations, events, decision, escalation and injection flags, and a proposal key if eligible. Use the proposal and current state to display the exact summary before approval. An approval payload has this shape. Replace the illustrative key with the key returned by that session.

```json
{"key":"00000000-0000-0000-0000-000000000000","order_id":"PL-1003","action":"cancel","amount":21999,"approve":true}
```

A declined proposal cannot be reactivated. An expired or superseded one requires another check. Confirm final state using /api/state when a transport error interrupts an approval. Retain the original key. Never infer settlement from an HTTP timeout.

| HTTP status | Meaning |
|---|---|
| 401 / 403 | Missing session or failed same-origin checks |
| 404 | No matching ticket or proposal in this ledger |
| 409 | Stale ticket or changed transaction |
| 422 | Invalid types, structured identifiers or extra fields |
| 429 | Request throttled |
| 503 | Database initialization failed |

An unknown order is a normal conversational result. A carrier 503 can be handled inside a successful chat request. Its attempts are shown in the event list.

A successful chat response includes trace steps with name, ms, input and output. The state endpoint attaches completed executor steps to the corresponding operation. No trace field can be sent back as an authorization. The input schemas reject additional fields.

A provider outage after session startup now returns a saved, escalated chat turn without a proposal. Ambiguous order text requests clarification. A proposal expires after 30 minutes. Already-used keys return their existing state for reconciliation. A matching replay never posts again. A state response includes each order’s current eligibility label. Preparing shipments are evaluated for cancellation. See docs/ARCHITECTURE.md for the settlement sequence.

## Dashboard evaluations

These routes use the same operator cookie and POST header. The dashboard never supplies a model, case definition, expected result or database path.

| Method | Path | Behavior |
|---|---|---|
| GET | /api/evaluations | Latest 25 runs in this desk, newest first. Only the newest includes detailed cases. |
| GET | /api/evaluations?run=UUID | Complete owner-scoped report or 404. |
| POST | /api/evaluations | Start with `{}`. Returns the same active run for this desk, 409 for another active desk or 429 for quota exhaustion. |
| POST | /api/evaluation-step | Send `{"id":"<run UUID>","index":0}` with the attempted count as the zero-based index. Claims at most one case and returns the updated report. Poll with the returned count. Stale requests return current progress. |

The shared database enforces one queued or running suite, a 60-second cooldown per desk and 12 starts per hour across the installation. Each case uses a separate temporary SQLite file. An atomic state update claims work, then releases the reporting connection before inference. Queued means ready for the next case. Running means a request holds the claim. Passed and Failed are completed suites. Error covers provider failure, configuration drift, interrupted work or budget expiry. Status reads and new starts expire runs after 120 seconds of inactivity or 15 minutes total. There is no background worker or cancellation endpoint.

The report's overall.total counts attempted cases. planned gives the suite size; not_run counts unattempted cases. overall.errors separates provider errors from assertion failures; the rate is passed / attempted, not a full-suite score for an interrupted run. An empty rate is null. Latency percentiles use summed agent turn times per ticket, excluding approval. Case duration includes setup, assertions and settlement. settlement_latency reports separately measured executor time and its sample count. A provider retry is attempted at most once with a numeric Retry-After of 0–2 seconds. Retried requests without complete usage data do not contribute fabricated token or cost totals. Usage and cost require complete provider data. The bundled CLI archive in /api/state.report is separate from /api/state.latest.

## Request tracking and quotas

Session, chat and evaluation-start requests share a fixed budget of 30 per server-observed client address per UTC minute. The shared database stores hashed address keys. A 429 includes Retry-After in seconds. This limits routine demo abuse, but shared addresses and clock boundaries affect fairness. It does not replace platform protection. Session authentication, exact proposal binding and settlement replay checks remain independent. API middleware includes X-Request-ID on processed responses. Tool events also have separate request identifiers.
