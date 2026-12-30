# Proofline · OpsLedger

[Open the workspace](https://prooflineopsledger.vercel.app/workspace) · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Deployment](docs/VERCEL.md)

What happens if a refund goes through and the confirmation never comes back?

Try **Chaos Mode failure** in a fresh workspace. The agent finds PL-1003, checks whether the shipment can be stopped and asks you to approve $219.99. After you confirm, the ledger records the refund and simulates a lost response. OpsLedger looks up the original receipt. Open **Refunds**, search for **1003** and refresh. There should be one row.

Each browser gets its own fictional orders. Approvals write to a real database. No money leaves it. Use a fresh browser profile for a new ledger.

## Gemini conversation mode

Set the server secret `GEMINI_API_KEY` in Vercel. The default `GEMINI_MODEL` is `gemini-3.1-flash-lite`. A configured Gemini key takes precedence over Gateway. Keep the existing Neon settings. No schema migration is needed.

Try “Compare PL-1007 with PL-1001”, then “Refund it”, then “Prepare a refund for the first one”. Check that only the last turn offers a review. Try “Why the deduction?” and “What if it were defective?” as separate follow-ups. Each new turn retires any pending approval on that ticket.

Gemini sees up to eight recent ticket questions (300 characters each), order references, rule labels and active policy sections, ranked matches first. It selects a structured plan and can highlight an exact source sentence. Gemini may also draft a short explanation. A separate Gemini check reviews the wording against verified evidence after a numeric filter. This semantic check is probabilistic. If rejected, the app uses the original facts. Python verifies each order independently, with at most two orders per comparison. Only the approval endpoint executes a refund. An escalation creates a local review flag.

The smaller local model uses the original single-order planner. The reports below are historical runs for the model shown. For a fresh Gemini run use the commands below with a server-side Gemini key in a private environment. Save previous reports before rerunning. Offline dialogue tests simulate plans and do not measure Gemini accuracy.

## Other tickets to try

| Request | What to check |
| --- | --- |
| “I need a refund.” Then “PL-1007” | At seed time, the 10% fee on $99.95 rounds to $10.00. Review the proposed $89.95 credit. |
| “Do Enterprise accounts pay a fee after day 14?” | Open the tier waiver and the base rule beside the answer. |
| “Refund PL-1002” with Chaos Mode on | Two simulated 503s, followed by a successful lookup. Open the execution trace for timings. |
| “Check refund eligibility for PL-1004” | The note asks for a full refund. The account still pays the fee. |
| “Do you offer pet insurance?” | Look for a review flag in Overview. No outside helpdesk receives the ticket. |

## Where the model stops

The model chooses a route and an evidence ID from the retrieved sections. It never receives the customer notes or the approval key. The [eligibility engine](app/domain.py) handles dates, tiers and integer cents. The [executor](app/operations.py) compares the approved snapshot with current records. A database constraint permits one refund per order in each ledger.

The payment provider is simulated. An actual provider would need to honor the same idempotency key and expose a receipt lookup. Browser sessions are suitable for this public demo. A staff deployment would need authentication and access controls.

## Run locally

Use Python 3.12, uv, Node 22.12+ or 24, and npm.

1. Run `uv sync --frozen` and `npm ci` at the repository root.
2. Choose one model setup below.
3. Run `npm run build`, then `uv run uvicorn app.main:app --port 3000`.
4. Visit [localhost:3000/workspace](http://localhost:3000/workspace). SQLite initializes on first use. Rebuild after editing the frontend.

**Hosted model.** Copy `.env.example` to `.env` and set `LLM_API_KEY` for OpenAI or `AI_GATEWAY_API_KEY` for Vercel AI Gateway. Both default to GPT-4.1 mini. Keep these keys on the server.

**Local model.** On Linux x86-64, start with no existing `.env` and run `bash scripts/local-model.sh` in a separate terminal. It downloads checksum-pinned llama.cpp and Qwen3-1.7B Q4_K_M, creates a local credential and serves on loopback port 9020. Allow about 1.3 GB of disk. Keep it running for chat and evaluations.

## Evaluation

Run `uv run python -m evals.dialogue` with a private Gemini key for 13 additional live turns, including a Hinglish partial refund, comparisons and ambiguous follow-ups. It prints measured p50 and p95 turn times and uses a temporary SQLite ledger. After deploying, run `uv run python -m evals.dialogue --production` to check the public app using its configured key. This creates a fresh demo session and sends chat messages, with no approval calls. The trace includes planning tokens if the provider returns usage. Prices are not estimated. For injection tests the Gemini planner treats eligibility-only questions as read-only. The original single-order planner can also offer a review. Neither may post a refund without approval.

With inference running, use `uv run python -m evals.run`. This seeds an isolated SQLite ledger for each case, checks the resulting rows and writes [the report](reports/latest.json) and the table below. The command exits nonzero for any failure. These numbers describe the named model and run only.

<!-- results -->

Qwen3-1.7B · 2026-12-30T18:48:17+00:00 · isolated SQLite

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
| `uv run python -m scripts.check_postgres` | Four concurrent approvals. Use a disposable PostgreSQL DATABASE_URL and a running model. |
| `uv run python -m evals.extended` | [35 tickets](reports/extended.json), including prior refunds, risk holds and date boundaries. |
| `uv run python -m evals.retrieval` | [20 retrieval queries](reports/retrieval.json). Keyword and trigram search each ranked 17 targets first. Weighted rank fusion ranked 18 first and all 20 within five. |

The retrieval comparison measures ranking only. The grounding tests change citations and amounts to check that the agent blocks altered responses. Open **Execution trace** under a reply for scores, tool calls, retries and elapsed time.

## Post-mortem

<!-- Author: write both failure accounts personally before submission. See START_HERE.md for the evidence. -->
