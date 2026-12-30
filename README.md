# Proofline · OpsLedger

[Open the workspace](https://prooflineopsledger.vercel.app/workspace) · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Deployment](docs/VERCEL.md)

What happens if a refund goes through and the confirmation never comes back?

Try **Chaos Mode failure** in a fresh workspace. The agent finds PL-1003, checks whether the shipment can be stopped and asks you to approve $219.99. After you confirm, the ledger records the refund and simulates a lost response. OpsLedger looks up the original receipt. Open **Refunds**, search for **1003** and refresh. There should be one row.

Each browser gets its own fictional orders. Approvals write to a real database. No money leaves it. Use a fresh browser profile for a new ledger.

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

With inference running, use `uv run python -m evals.run`. This seeds an isolated SQLite ledger for each case, checks the resulting rows and writes [the report](reports/latest.json) and the table below. The command exits nonzero for any failure. These numbers describe the named model and run only.

<!-- results -->

Qwen3-1.7B · 2026-12-30T17:39:26+00:00 · isolated SQLite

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
