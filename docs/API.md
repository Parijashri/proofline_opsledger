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
