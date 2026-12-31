# Proofline · OpsLedger

[Open the workspace](https://prooflineopsledger.vercel.app/workspace) · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Deployment](docs/VERCEL.md)

Proofline is a customer support workspace for investigating returns and cancellations. An operator can resolve a policy conflict, inspect a proposed credit and decide whether to post it. The execution trace shows which evidence and ledger entries led to the result.

React 19, TypeScript and Vite serve the interface. FastAPI and Pydantic validate tickets and tool calls. The planner selects a route, hybrid retrieval finds policy sections, and Python calculates a decision in integer cents. The operator can decline or approve in a separate dialog. The executor rechecks the order and records a receipt. See the [requirement audit](docs/IMPLEMENTATION_AUDIT.md) and [historical verification report](docs/VERIFICATION.md). See the [release report](docs/RELEASE.md) for current local evidence and outstanding deployment checks.

[Try the demo](#try-a-lost-confirmation) · [Run locally](#run-locally) · [Evaluation results](#evaluation) · [Post-mortem](#post-mortem)

![Support Agent with three sample cases and the order lookup panel](docs/workspace.webp)

## Try a lost confirmation

Try **Chaos Mode failure** in a fresh workspace. The agent finds PL-1003, checks whether the shipment can be stopped and asks you to approve $219.99. After you confirm, the ledger records the refund and simulates a lost response. OpsLedger looks up the original receipt. Open **Refunds**, search for **1003** and refresh. There should be one row.

Use the stable public alias linked above, not a deployment-specific preview URL that may require Vercel login. Each browser gets its own fictional orders. Approvals write to a real database. No money leaves it. Use a fresh browser profile for a new ledger.

## Gemini conversation mode

Set the server secret `GEMINI_API_KEY` in Vercel. The default `GEMINI_MODEL` is `gemini-3.1-flash-lite`. A configured Gemini key takes precedence over Gateway. Keep the persistent PostgreSQL connection configured. Startup adds the evaluation history table and indexes automatically.

Try “Compare PL-1007 with PL-1001”, then “Refund it”, then “Prepare a refund for the first one”. Check that only the last turn offers a review. Try “Why the deduction?” and “What if it were defective?” as separate follow-ups. Each new turn retires any pending approval on that ticket.

Gemini sees up to eight recent ticket questions (300 characters each), order references, rule labels and active policy sections, ranked matches first. It selects a structured plan and can highlight an exact source sentence. Gemini can nominate a sentence for emphasis. Only a full sentence from a verified cited line can be promoted. A numeric filter and an optional second model review can reject it. The original cited lines stay visible. Topic checks cover selected high-confidence queries and cannot guarantee semantic relevance for every question. Python verifies each order independently, with at most two orders per comparison. Only the approval endpoint executes a refund. An escalation creates a local review flag.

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

The model chooses an allowlisted route and section identifier. The server extracts order IDs, checks references and validates the chosen evidence. The 11 policy documents use section IDs, effective dates and scoped overrides. E1 extends the EU window, A1 waives Enterprise fees and D1 changes only the verified-defect fee from July 2025. Keyword scores and sparse character-trigram TF-IDF cosine ranks combine through weighted reciprocal rank fusion. The server checks quoted sections, rejects known topic mismatches, validates the reviewed policy corpus against policies/manifest.sha256, and recalculates decisions before presenting a proposal. The relevance guard handles defined topics and exceptions; it is not general semantic entailment.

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

See [release checks and raw reports](docs/RELEASE.md) for the latest local measurements and [the code walkthrough](docs/INTERVIEW.md) for the main execution paths.

Run `RULES_ONLY=1 uv run python -m evals.answers` to compare complete answers with the same rules planner and 20 fixed questions. [Recorded results](reports/answers.json) show 20/20 for keyword, 19/20 for sparse vector and 20/20 for hybrid. All three abstained on the six unsupported questions. On this sample fusion improved first-place retrieval on a separate ranking benchmark without improving answer correctness over keyword search.

Open **Evaluations → Run Evaluations** to execute the 15 checks with this server’s planner. Each browser-driven step runs one case in disposable SQLite and commits the result to the workspace database. Keep the page open or return within two minutes. Reloading resumes a queued run. Completed runs remain available in the history selector. Only a deliberate start initiates a new run. The selector also exposes the [historical CLI report](reports/latest.json). Its recorded model and timestamp apply only to that run.

The dashboard shows attempted cases, passed cases, assertion failures, provider errors and cases not run. Its rate is passes divided by attempted cases, including provider errors as non-passes, not a claim about the entire suite. The planner retries an explicit numeric Retry-After of at most two seconds once; a longer or absent delay stops with escalation rather than switching to rules. Token totals require provider usage for every call. Estimated USD also requires both operator-supplied prices. Missing metrics show N/A. See [run limits and status semantics](docs/API.md#dashboard-evaluations).

**Local results (31 December 2026).** The rules planner passed 15/15 required cases and 41/41 extended cases, and 137 Python tests passed. All seven local Chromium journeys passed. PostgreSQL retained exactly one receipt per tested order after concurrent approvals and a database restart. The extended suite retains the original 35 and adds six new cases. Provider transports in Python tests use doubles; this is not a measured Gemini pass rate. See the [current extended results](reports/rules/extended-current.json).

**Local model.** Qwen3-1.7B passed 15/15 twice with 3/3 per group. The [final 41-case run](reports/release/qwen-extended.json) passed 41/41 with the shipment guard enabled. See the [first run](reports/release/qwen-first.json), [repeat](reports/release/qwen-repeat.json) and [timing and revision notes](docs/RELEASE.md). These are local model results only.

**Hosted Gemini before stabilization (independent audit).** The dialogue suite passed 13/13 turns (median 899 ms; p95 2,017 ms). The mandatory dashboard run stopped after seven attempts: three passed, three failed because the evaluator indexed an uncited check-only status line, and one encountered a provider rate limit; eight were not run. The assertion defect is reproduced and fixed locally. These historical hosted figures were supplied with the earlier stabilization notes. This release was tested against disposable PostgreSQL. Current hosted Gemini results and redeployment persistence are unverified. Historical model reports are not current results.

Run `uv run python -m evals.dialogue` with a private Gemini key for 13 additional live turns, including a Hinglish partial refund, comparisons and ambiguous follow-ups. It prints measured p50 and p95 turn times and uses a temporary SQLite ledger. After deploying, run `uv run python -m evals.dialogue --production` to check the public app using its configured key. This creates a fresh demo session and sends chat messages, with no approval calls. The trace includes planning tokens if the provider returns usage. Eligibility-only inquiries are read-only. A separate explicit request can prepare a proposal.

Run `uv run python -m evals.run` with the selected planner. For a reproducible no-key run, use `RULES_ONLY=1 uv run python -m evals.run`. This seeds a distinct desk per case in a temporary SQLite database, checks the resulting rows and writes [rules results](reports/rules/latest.json) or reports/current.json for a configured model. Set EVAL_REPORT_PATH to retain separate runs. The runner no longer rewrites README; the table below records the measured local rules run. The command exits nonzero for any failure. These numbers describe the named model and run only.

<!-- results -->

Local rules · 2026-12-31T05:16:42+00:00 · isolated SQLite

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
| `uv run python -m evals.extended` | [41 current rules tickets](reports/rules/extended-current.json) or reports/extended-current.json for a configured model, including prior refunds, risk holds and date boundaries. |
| `uv run python -m evals.retrieval` | [20 retrieval queries](reports/retrieval.json). Keyword and trigram search each ranked 17 targets first. Weighted rank fusion ranked 18 first and all 20 within five. |

Historical runs compared Qwen and rules on the same 15 tickets. See the [planner comparison](docs/VERIFICATION.md#planner-comparison-on-the-required-tickets) for measured latency, tokens and limitations.

Local rules turn latency: p50 3 ms, p95 305 ms across 15 tickets (includes the intentional retry delay; excludes approval). Executor p50 3.01 ms and p95 3.21 ms across 3 simulated operations. Provider tokens and USD cost are N/A for rules mode. The retrieval comparison measures ranking only. The grounding tests change citations and amounts to check that the agent blocks altered responses. Open **Execution trace** under a reply for scores, tool calls, retries and elapsed time.

Session creation, chat and evaluation starts share a database-backed budget of 30 requests per client per fixed minute. Users behind a shared IP can share this budget. A request identifier appears in API response headers. The model context is bounded, but stored history still needs a retention policy.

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

This is a synthetic demo. The browser cookie isolates a desk but cannot prove a human clicked the review button. Staff authentication, authorization, stronger abuse controls, audit retention and a real payment provider are production prerequisites. Escalations stay in Overview. Recovery runs on startup and state reads. Rule routing has limited language coverage. Model routing and optional paraphrase review can misinterpret questions. The manifest detects unreviewed changes to the loaded corpus, not an attacker who can change both code and manifest. Policy changes need human review, updated business rules and a regenerated manifest. New wording and multilingual intent detection remain probabilistic. Local Chromium results are recorded in the release checks. Hosted reviewer access and managed database durability still require a check on the published revision. Only synthetic customer information belongs in the workspace.

## Reviewing a decision

Open **View policies** in the workspace and search for `E1`, `Enterprise` or `verified defect`. Expand a document to inspect the version, effective date, scope and original sections. On an eligible order, open **Refund calculation** to check the arithmetic. In **Evaluations**, expand a failed ticket to compare its final turn with the expected tools, refund and sources. **Download JSON** saves the selected run, including its completed turns. The retrieval comparison uses the separate [recorded ranking benchmark](reports/retrieval.json).

### What would a duplicate refund cost?

PL-1003 has one authorized credit of $219.99. Two successful credits would total $439.98, leaving **$219.99 in excess payments**. The simulated timeout tests whether the ledger ends with one receipt. A timeout alone tells me nothing about whether the credit settled.

For each order, potential overpayment is `max(0, settled credits − authorized amount)`. A pending proposal contributes no settled credit. A waived fee is part of the authorized refund. All orders are synthetic, so this example establishes neither real losses nor savings. Inference cost is reported separately.

## Post-mortem

### How did the agent find the right order and still miss the refund?

My first evaluation run passed 13 out of 15 cases. Both failures showed up as missing citations, which initially made the problem look like a retrieval issue. The execution traces told a different story.

In both cases, the agent had stopped after looking up the order. It never reached the eligibility engine, which meant there was no refund decision to support with a citation.

The interesting part was that both failures involved conversational memory, but fixing them required handling memory differently.

### 01. Remembering a little too much

The first conversation went something like this.

> Look up PL-1001.
>
> Actually refund PL-1009 instead.

The agent successfully switched to PL-1009. However, it carried forward the previous action and performed another lookup.

The fix was to clear the previous intent and question in `app/agent.py` whenever a customer explicitly introduced a new order along with a new instruction.

There was a small detail to take care of here. If a customer asks for a refund and the agent requests their order ID, replying with just “PL-1009” should still complete the original request.

After the change, the agent correctly identified that the order qualified under the EU's 45-day return window. The standard restocking fee still applied.

| Calculation | Amount |
|---|---:|
| Original payment | $54.00 |
| Restocking fee (10%) | $5.40 |
| Proposed refund | $48.60 |

### 02. Forgetting the right things

The second failure involved the same order throughout the conversation.

> Check the shipping status for PL-1003.
>
> Cancel that shipment and refund it.

The agent repeated the lookup instead of checking whether the shipment could be cancelled.

This was slightly different from the previous case. Clearing the entire context would have left the agent wondering which shipment the customer was referring to.

The solution was to retain the active order ID while clearing the previous action and irrelevant policy results before processing the follow-up.

The agent then correctly checked the dispatch conditions under C1 and prepared a refund proposal of $219.99 for human approval.

The next evaluation run passed all 15 required cases.

### Something the evaluation score didn't tell me

While testing Proofline, I typed a very simple message.

“I have a problem with something I ordered.”

I expected the agent to ask me for my order details. When it didn't respond as expected, I realised how easy it was to overlook something so basic while working on comparatively complicated features.

I had been looking at policy conflicts, refund calculations, duplicate transactions and failure recovery. Meanwhile, a customer could struggle to get past the very first message.

That interaction made me look at the application a little differently. I wanted someone to be able to open Proofline and describe their problem without having to figure out how to talk to the system first.

### Why the financial side mattered to me

At one point, I also started wondering how much money a business could actually lose if the same refund went through twice.

Taking PL-1003 as an example, the original payment was $219.99. Processing it twice would credit $439.98, resulting in a potential excess payment of $219.99 from a single ticket.

Although the transactions in Proofline are simulated, putting an actual figure against the failure made the purpose of idempotency and reconciliation much clearer.

A timeout doesn't necessarily mean a payment failed. Sometimes the payment succeeded and only the confirmation was lost. That distinction is particularly important when money is involved.

### What I would improve next

Getting 15/15 on the required evaluation suite didn't mean every conversation worked perfectly.

During further testing with Gemini, an explicit request to compare two refund estimates behaved inconsistently across runs. The backend now handles clearly specified two-order comparisons through a read-only path, with regression tests checking both calculated amounts and the absence of an approval proposal.

The fix has been tested locally. A fresh hosted evaluation is still pending.

Given another week, I would spend more time testing conversations that don't follow the expected sequence, especially incomplete requests, mixed-language conversations and customers changing their minds multiple times.

I would also explore how the system behaves with a larger policy library and more simultaneous requests.

### What I'm taking away from Proofline

One thing I would want to preserve as this project grows is the ability to question every decision the agent makes.

If a customer asks why they received $48.60 instead of $54.00, I want to be able to show them exactly where the difference came from.

If a refund times out, I want to know whether the money was actually credited before attempting anything else.

And if the agent doesn't have enough information, I would much rather have it ask one more question than confidently make the wrong decision.

That's the kind of support system I wanted Proofline to become.

### Evaluation evidence

- [Initial evaluation — 13/15](reports/initial.json)
- [Conversation context fix](reports/context-fix.patch)
- [Evaluation after the fix — 15/15](reports/baseline.json)
- [Extended rules evaluation — 35/35](reports/rules/extended.json)
- [Detailed verification results](docs/VERIFICATION.md)
