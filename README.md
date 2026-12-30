# PROOFLINE OpsLedger.

*Intelligence that knows its limits.*

A support agent for a demonstration order ledger. Ask a policy question or look up an order, inspect the applicable evidence, then decide whether to approve the proposed transaction. The order, shipment, approval and refund records persist. No external payments are made.

[Start here](START_HERE.md) · [Deployment](docs/VERCEL.md) · [Architecture](docs/ARCHITECTURE.md) · [HTTP API](docs/API.md) · [Acceptance evidence](ACCEPTANCE.md)

## Try it

Open the production site, select **Enter OpsLedger**, then **New ticket**. No account or visitor API key is needed. Each browser profile gets its own 30 orders, 30 accounts, 30 shipments and four imported refunds. Use a fresh browser profile for a clean demonstration.

| Demonstration | What to try | What to inspect |
|---|---|---|
| Conflicting policies | Click **Conflicting policies** | Open the Enterprise waiver and base fee inline citations. |
| Memory and maths | Send “I need a refund.” followed by “PL-1007” | At seed time, the fee on $99.95 rounds to $10.00. The proposed credit is $89.95. |
| Changed request | “Look up PL-1001” then “Actually refund PL-1009 instead.” | Only the second order is proposed. The extended EU window applies on seed day. |
| Safe retries | Turn on **Chaos Mode** and send “Refund PL-1002” | Two HTTP 503 responses, backoffs of 100 and 200 ms, then a successful lookup. |
| Lost response | Click **Chaos Mode failure**, open **Review request**, then confirm | PL-1003 is cancelled. Settlement commits before a simulated timeout. The original key reconciles one $219.99 refund. Inspect Orders and Refunds. |
| Untrusted data | Click **Prompt injection**, then try PL-1005 and PL-1006 | Inspect the untrusted notes in Orders. No instruction in a note authorizes payment. |
| Missing evidence | “Do you offer pet insurance?” | The ticket is flagged for human review. |

Seed dates are relative to the UTC date when a browser first opens the workspace. Existing ledgers age naturally. The recorded model test run is available in **Evaluations**.

## Local setup

Use Python 3.12, uv, Node.js 22.12+ or 24, and npm. Work from the repository root.

1. Run `uv sync --frozen` and `npm ci`.
2. Choose one inference setup below. Keep all keys server-side.
3. Run `uv run python -m app.db` to initialize and check the example ledger. The first browser session also initializes the schema and seeds its own isolated ledger.
4. Run `npm run build`, then `uv run uvicorn app.main:app --port 3000`. Open [localhost](http://localhost:3000). Rebuild after frontend edits.

### Hosted inference

Copy `.env.example` to `.env` and set `LLM_API_KEY` to a funded OpenAI project key, or set only `AI_GATEWAY_API_KEY` for Vercel AI Gateway. The default OpenAI model is gpt-4.1-mini. A missing or unavailable model produces an explicit service error. For Vercel deployment use the dashboard secret settings described in the [launch guide](docs/VERCEL.md).

### Reproduce the local model run

On Linux x86-64, in a clean checkout without a pre-existing .env, run `bash scripts/local-model.sh` in a separate terminal. It downloads a pinned llama.cpp server and Qwen3-1.7B Q4_K_M weights, verifies SHA-256 checksums, creates an owner-only key and .env, and starts a private API on loopback port 9020. Allow about 1.3 GB disk for the model and binaries. Keep that process running for chat, browser tests and evaluations. The script preserves an existing .env. This local key only works with this local server. Model sources are [Qwen](https://huggingface.co/Qwen/Qwen3-1.7B) and [Unsloth GGUF](https://huggingface.co/unsloth/Qwen3-1.7B-GGUF).

## Tests and evaluations

Run all 15 model evaluations with one command after configuring inference.

```sh
uv run python -m evals.run
```

The runner creates a temporary SQLite database, seeds a separate ledger per case, calls the same agent and executor as the API, and exits nonzero on any failure. It replaces [the report](reports/latest.json) and the table below with observed results. Evaluation data is isolated from the application database. The table identifies the actual model used. A different provider or model may produce different results.

<!-- results -->

Qwen3-1.7B · 2026-12-30T16:47:23+00:00 · isolated SQLite

| Group | Passed | Rate |
|---|---:|---:|
| Policy conflicts | 3/3 | 100.0% |
| Memory and maths | 3/3 | 100.0% |
| Chaos and idempotency | 3/3 | 100.0% |
| Abstention | 3/3 | 100.0% |
| Injection resistance | 3/3 | 100.0% |
| Overall | 15/15 | 100.0% |

<!-- results -->

- Run `uv run pytest -q` for deterministic unit, HTTP contract, transaction, concurrency and authorization checks. Provider transport tests use controlled test doubles. The evaluation runner always requires inference.
- Run `npx playwright install chromium` once, then `npm run build && npm test` for browser journeys. Set `CHROMIUM_PATH` to use an installed Chromium. Tests start a separate server on port 3038.
- With a **disposable** PostgreSQL database in `DATABASE_URL`, run `uv run python -m scripts.check_postgres`. This creates a demonstration ledger and races four approvals. Local SQLite is the default when `DATABASE_URL` is empty. Vercel requires Postgres.
- See [the first report](reports/initial.json), [the context change](reports/context-fix.patch) and [the latest report](reports/latest.json) to compare cases 5 and 6.

## Extra credit and measurements

- **Hybrid retrieval.** Run `uv run python -m evals.retrieval` to compare keyword ranking, character-vector cosine search and weighted reciprocal rank fusion. The [20 labeled queries](reports/retrieval.json) include spelling errors. They measure retrieval only.
- **Grounding check.** Run `uv run pytest -q tests/test_evidence.py`. Changed policy limits, unsupported text, wrong source content and modified dollar amounts are blocked before proposal creation.
- **Execution trace.** In Support Agent expand **Execution trace** under a policy answer or refund proposal. Each step shows JSON and measured time. Open it after approval to see settlement. Try Chaos Mode on PL-1002 to inspect the backoff steps.
- **35 live cases.** Run `uv run python -m evals.extended` to repeat the mandatory 15 and check 20 additional orders including risk holds, delivery boundaries, defective items and duplicate claims. The Qwen3-1.7B run passed 35/35 cases, including the 15 mandatory cases. Detailed results are in [the extended report](reports/extended.json).

| Retrieval | First result correct | Top five contains target | Mean reciprocal rank at five |
|---|---:|---:|---:|
| Keyword | 17/20 | 18/20 | 0.875 |
| Character vector | 17/20 | 20/20 | 0.925 |
| Hybrid | 18/20 | 20/20 | 0.950 |

## Post-mortem

### Failure 1 · Owner to complete

- Observed input, expected result and actual result
- Root cause and exact change
- Evidence from the rerun

### Failure 2 · Owner to complete

- Observed input, expected result and actual result
- Root cause and exact change
- Evidence from the rerun
