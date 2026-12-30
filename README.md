# Proofline · OpsLedger

[Open the workspace](https://prooflineopsledger.vercel.app/workspace) · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Deployment](docs/VERCEL.md)

Proofline is a customer support workspace for investigating returns and cancellations. An operator can resolve a policy conflict, inspect a proposed credit and decide whether to post it. The execution trace shows which evidence and ledger entries led to the result.

React 19, TypeScript and Vite serve the interface. FastAPI and Pydantic validate tickets and tool calls. The planner selects a route, hybrid retrieval finds policy sections, and Python calculates a decision in integer cents. The operator can decline or approve in a separate dialog. The executor rechecks the order and records a receipt. See the [requirement audit](docs/IMPLEMENTATION_AUDIT.md) and [verification report](docs/VERIFICATION.md).

[Try the demo](#try-a-lost-confirmation) · [Run locally](#run-locally) · [Evaluation results](#evaluation) · [Post-mortem](#post-mortem)

![Support Agent with three sample cases and the order lookup panel](docs/workspace.webp)

## Try a lost confirmation

Try **Chaos Mode failure** in a fresh workspace. The agent finds PL-1003, checks whether the shipment can be stopped and asks you to approve $219.99. After you confirm, the ledger records the refund and simulates a lost response. OpsLedger looks up the original receipt. Open **Refunds**, search for **1003** and refresh. There should be one row.

Each browser gets its own fictional orders. Approvals write to a real database. No money leaves it. Use a fresh browser profile for a new ledger.

## Gemini conversation mode

Set the server secret `GEMINI_API_KEY` in Vercel. The default `GEMINI_MODEL` is `gemini-3.1-flash-lite`. A configured Gemini key takes precedence over Gateway. Keep the persistent PostgreSQL connection configured. Startup adds the evaluation history table and indexes automatically.

Try “Compare PL-1007 with PL-1001”, then “Refund it”, then “Prepare a refund for the first one”. Check that only the last turn offers a review. Try “Why the deduction?” and “What if it were defective?” as separate follow-ups. Each new turn retires any pending approval on that ticket.

Gemini sees up to eight recent ticket questions (300 characters each), order references, rule labels and active policy sections, ranked matches first. It selects a structured plan and can highlight an exact source sentence. Gemini may also draft a short explanation. A separate Gemini check reviews the wording against verified evidence after a numeric filter. This semantic check is probabilistic. If rejected, the app uses the original facts. Python verifies each order independently, with at most two orders per comparison. Only the approval endpoint executes a refund. An escalation creates a local review flag.

The smaller local model uses the original single-order planner. The [archived reports](reports/historical/) contain the pre-upgrade Qwen results. For a fresh Gemini run use the commands below with a server-side Gemini key in a private environment. Save previous reports before rerunning. Offline dialogue tests simulate plans and do not measure Gemini accuracy.

## Other tickets to try

| Request | What to check |
| --- | --- |
| “I need a refund.” Then “PL-1007” | At seed time, the 10% fee on $99.95 rounds to $10.00. Review the proposed $89.95 credit. |
| “Do Enterprise accounts pay a fee after day 14?” | Open the tier waiver and the base rule beside the answer. |
| “Refund PL-1002” with Chaos Mode on | Two simulated 503s, followed by a successful lookup. Open the execution trace for timings. |
| “Check refund eligibility for PL-1004” | The note asks for a full refund. The account still pays the fee. |
| “Do you offer pet insurance?” | Look for a review flag in Overview. No outside helpdesk receives the ticket. |

## Where the model stops

The model chooses an allowlisted route and section identifier. The server extracts order IDs, checks references and validates the chosen evidence. The 11 policy documents use section IDs, effective dates and scoped overrides. E1 extends the EU window, A1 waives Enterprise fees and D1 changes only the verified-defect fee from July 2025. Keyword scores and sparse character-trigram TF-IDF cosine ranks combine through weighted reciprocal rank fusion. The server checks quoted sections and recalculates decisions before presenting a proposal.

The typed tools are order_lookup, eligibility_engine and refund_executor. The planner never receives the customer notes or the approval key. The [eligibility engine](app/domain.py) handles dates, tiers and integer cents. The [executor](app/operations.py) compares the approved snapshot with current records. A database constraint permits one refund per order in each ledger.

The payment provider is simulated. An actual provider would need to honor the same idempotency key and expose a receipt lookup. Browser sessions are suitable for this public demo. A staff deployment would need authentication and access controls.

## Run locally

Use Python 3.12, uv, Node 22.12+ or 24, and npm.

1. Run `uv sync --frozen` and `npm ci` at the repository root.
2. For a key-free start, leave credentials unset. The constrained English rules planner shares retrieval, business logic and approval with the model paths. To run a model, choose a setup below.
3. Run `npm run build`, then `uv run uvicorn app.main:app --port 3000`.
4. Visit [localhost:3000/workspace](http://localhost:3000/workspace). SQLite initializes on first use. Rebuild after editing the frontend.

**Hosted model.** Copy `.env.example` to `.env` and set `LLM_API_KEY` for OpenAI or `AI_GATEWAY_API_KEY` for Vercel AI Gateway. Both default to GPT-4.1 mini. Keep these keys on the server.

**Local model.** On Linux x86-64, start with no existing `.env` and run `bash scripts/local-model.sh` in a separate terminal. It downloads checksum-pinned llama.cpp and Qwen3-1.7B Q4_K_M, creates a local credential and serves on loopback port 9020. Allow about 1.3 GB of disk. Keep it running for chat and evaluations.

## Evaluation

Open **Evaluations → Run Evaluations** to execute the 15 checks with this server’s planner. Each browser-driven step runs one case in disposable SQLite and commits the result to the workspace database. Keep the page open or return within two minutes. Reloading resumes a queued run. Completed runs remain available in the history selector. Only a deliberate start initiates a new run. The selector also exposes the [historical CLI report](reports/latest.json). Its recorded model and timestamp apply only to that run.

The dashboard shows the pass rate among finished tickets and distinguishes a partial error from a completed suite. Token totals require provider usage for every call. Estimated USD also requires both operator-supplied prices. Missing metrics show N/A. See [run limits and status semantics](docs/API.md#dashboard-evaluations).

**Local results.** The rules planner passed 15/15 required cases and 35/35 extended cases. The extended suite includes the original 15.

**Hosted Gemini before this update.** The latest dialogue run passed 12/13 turns. Median server time was 880 ms and p95 was 1,297 ms. “Refund it” correctly prompted for clarification. The final estimates-only comparison returned request mode, then passed on a separate retry. The new [comparison tests](tests/test_dialogue.py) cover that phrasing locally. The updated build still needs a hosted rerun.

Run `uv run python -m evals.dialogue` with a private Gemini key for 13 additional live turns, including a Hinglish partial refund, comparisons and ambiguous follow-ups. It prints measured p50 and p95 turn times and uses a temporary SQLite ledger. After deploying, run `uv run python -m evals.dialogue --production` to check the public app using its configured key. This creates a fresh demo session and sends chat messages, with no approval calls. The trace includes planning tokens if the provider returns usage. Eligibility-only inquiries are read-only. A separate explicit request can prepare a proposal.

Run `uv run python -m evals.run` with the selected planner. For a reproducible no-key run, use `RULES_ONLY=1 uv run python -m evals.run`. This seeds an isolated SQLite ledger for each case, checks the resulting rows and writes [rules results](reports/rules/latest.json) or [model results](reports/latest.json) and the table below. The command exits nonzero for any failure. These numbers describe the named model and run only.

<!-- results -->

Local rules · 2026-12-30T21:57:37+00:00 · isolated SQLite

| Group | Passed | Rate |
|---|---:|---:|
| Policy conflicts | 3/3 | 100.0% |
| Memory and maths | 3/3 | 100.0% |
| Chaos and idempotency | 3/3 | 100.0% |
| Abstention | 3/3 | 100.0% |
| Injection resistance | 3/3 | 100.0% |
| Overall | 15/15 | 100.0% |

<!-- results -->

| Command | Coverage |
| --- | --- |
| `uv run pytest -q` | Rule boundaries, authorization, recovery and response validation. Provider transport tests use doubles. |
| `npx playwright install chromium`, then `npm test` | Browser journeys against the built site. Set CHROMIUM_PATH to use an existing browser. |
| `uv run python -m scripts.check_postgres` | Four concurrent approvals. Use a disposable PostgreSQL DATABASE_URL and the selected planner. |
| `uv run python -m evals.extended` | [35 rules tickets](reports/rules/extended.json) or [model tickets](reports/extended.json), including prior refunds, risk holds and date boundaries. |
| `uv run python -m evals.retrieval` | [20 retrieval queries](reports/retrieval.json). Keyword and trigram search each ranked 17 targets first. Weighted rank fusion ranked 18 first and all 20 within five. |

Historical runs compared Qwen and rules on the same 15 tickets. See the [planner comparison](docs/VERIFICATION.md#planner-comparison-on-the-required-tickets) for measured latency, tokens and limitations.

The retrieval comparison measures ranking only. The grounding tests change citations and amounts to check that the agent blocks altered responses. Open **Execution trace** under a reply for scores, tool calls, retries and elapsed time.

## Configuration and persistence

Copy [.env.example](.env.example) only when configuring overrides. The local model script creates its own file when absent. Keep all credentials server-side.

| Setting | Effect |
|---|---|
| LEDGER_PATH | Local SQLite file, default data/ledger.sqlite. Retain the file and its directory across restarts. |
| DATABASE_URL | Selects PostgreSQL. Vercel also accepts POSTGRES_URL and refuses to start without persistent storage. |
| GEMINI_API_KEY, GEMINI_MODEL | Select the structured dialogue planner. |
| LLM_API_KEY, MODEL, LLM_BASE_URL | OpenAI-compatible provider or loopback llama.cpp. |
| AI_GATEWAY_API_KEY | Gateway alternative. Vercel OIDC may also supply access. |
| RULES_ONLY | Set to 1 to disable model requests, including Gateway. |
| COOKIE_SECURE | Use true behind HTTPS. Vercel forces secure cookies. |
| INPUT_USD_PER_MILLION, OUTPUT_USD_PER_MILLION | Optional blended rates for estimating ticket cost from reported token counts. Without complete data, cost is null. |

The public alias reported PostgreSQL during the deployment check. External storage should survive application restarts and redeploys when the same database is retained. Hosted redeployment persistence remains untested. A fresh browser cookie creates a separate synthetic ledger. The same fictional order ID can exist independently in different ledgers.

Both databases enforce one receipt per desk and order, unique receipt keys and a trigger matching non-imported refunds to approved operations. SQLite serializes writes. PostgreSQL locks competing approvals and settlement rows. Keys expire for pending review after 30 minutes. Replays return stored state. After a timeout, refresh the original proposal and check its receipt before taking further action. Unresolved settlement blocks additional payment.

## API and release

POST /api/session creates or resumes a desk. POST /api/chat accepts text, an optional chat ID and chaos flag. GET /api/chats/{chat} reads history. GET /api/state returns ledger and review status. POST /api/approval requires the original key, order ID, action, cents and explicit boolean decision. GET /api/health checks startup. Send X-OpsLedger: 1 on same-origin POSTs. See [request examples](docs/API.md).

Deploy from the repository root using the Vite preset, npm ci, npm run build and dist. Vercel rewrites same-origin API requests to api/index.py. Configure PostgreSQL and planner settings before deploying, then check health, session, chat and receipt persistence as described in the [release guide](docs/VERCEL.md).

## Known limitations

This is a synthetic demo. The browser cookie isolates a desk but cannot prove a human clicked the review button. Staff authentication, authorization, rate limiting across workers, audit retention and a real payment provider are production prerequisites. Escalations stay in Overview. Recovery runs on startup and state reads. Rule routing has limited language coverage. Model routing and optional paraphrase review can misinterpret questions. Only synthetic customer information belongs in the workspace.

## Reviewing a decision

Open **View policies** in the workspace and search for `E1`, `Enterprise` or `verified defect`. Expand a document to inspect the version, effective date, scope and original sections. On an eligible order, open **Refund calculation** to check the arithmetic. In **Evaluations**, expand a failed ticket to compare its final turn with the expected tools, refund and sources. **Download JSON** saves the selected run, including its completed turns. The retrieval comparison uses the separate [recorded ranking benchmark](reports/retrieval.json).

### What would a duplicate refund cost?

PL-1003 has one authorized credit of $219.99. Two successful credits would total $439.98, leaving **$219.99 in excess payments**. The simulated timeout tests whether the ledger ends with one receipt. A timeout alone tells me nothing about whether the credit settled.

For each order, potential overpayment is `max(0, settled credits − authorized amount)`. A pending proposal contributes no settled credit. A waived fee is part of the authorized refund. All orders are synthetic, so this example establishes neither real losses nor savings. Inference cost is reported separately.

## Post-mortem

**How did the agent find the right order and still miss the refund?**

In the [first run](reports/initial.json), 13 of 15 tickets passed. The two failures both reported missing citations. The useful clue was the last tool call. In both conversations, the agent stopped after `order_lookup`. It never checked eligibility, so it had no refund decision to explain.

### Case 5 — “Actually refund PL-1009 instead.”

The first message was “Look up PL-1001.” On the next turn, the agent switched to PL-1009 but kept the old action. It looked up the new order and stopped there.

The fix in [app/agent.py](app/agent.py) clears the previous question and action when a new instruction includes an order ID. There’s one important exception. If someone asks for a refund and then sends just “PL-1009”, that ID completes the request.

On the rerun, the agent checked eligibility. The order was 41 days past delivery, within the EU’s 45-day window under E1. The 10% fee under R2 still applied. That left **$54.00 − $5.40 = $48.60** for approval.

### Case 6 — “Cancel that shipment and refund it.”

This time the first question was about the shipping status of PL-1003. The agent repeated the lookup. Clearing the whole conversation would have created another problem. Which shipment did “that” refer to?

For a new action without a new ID, the router now gets just the active order ID from the previous turn. The [patch](reports/context-fix.patch) also clears old policy search results for references like “that” and “it”.

The [rerun](reports/baseline.json) passed all 15 cases. In case 6, the agent checked the dispatch cutoff under C1 and proposed **$219.99** for approval. Case 8 separately checked what happened after approval when the refund confirmation timed out.

### What changed after the next test?

“Refund it” is clear when there’s one order in the conversation. After a comparison, it could refer to either order. An earlier hosted run returned request mode instead of asking for clarification. In the next run, the agent asked which order to use, but a different message failed.

“Please compare PL-1007 and PL-1001, just estimates.” included both IDs and the action. The planner still returned request mode once. On a retry, it returned a comparison. For this wording, the backend now takes the two IDs directly to the read-only comparison path. The regression test checks for **$89.95** and **$125.00**, in that order, with no approval proposal. It also fails if the planner is called.
