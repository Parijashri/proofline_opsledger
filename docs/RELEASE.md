# Release verification · 31 December 2026

This source integrates the stabilization changes uploaded in GitHub revision b66ad61, plus additional corrections. The earlier [stabilization notes](STABILIZATION.md) and [verification notes](VERIFICATION.md) are historical. The author’s original post-mortem is preserved.

- Fixed mismatched amounts expressed in common currencies, effective-date checks on regional and tier exceptions, false success after blocked shipment restoration, and settlement after a cancelled-shipment write affected no rows.
- Preserved original approval and database constraints. The executor requires the expected shipment transition and rechecks the shipment before posting. The PostgreSQL integration checks a four-way replay and a race between two distinct keys. The restart readback checks each posted amount.
- The verified policy text stays visible. The optional emphasis can only display an exact sentence from its cited line. The evaluator independently checks any extra displayed sentence. A topic guard rejects selected mismatched policy subjects. These checks do not prove unrestricted semantic understanding.
- Added a shared request budget, per-request identifiers, measured verification time and status labels. The planner context is bounded to eight recent turns. Older tickets remain in storage. This is a public synthetic demo with no real banking integration or staff identity system.
- A failed attempt to restore dispatch now escalates. A confirmed cancellation is required for payment. See [additional baseline failures](../reports/stabilization/additional-before.txt) and [the cancellation regression](../reports/stabilization/transition-before.txt).
- The answer experiment runs the same English rules planner on the same 20 questions, changing only the retrieval mode. Keyword and hybrid each produced 14/14 canonical source sets and 6/6 abstentions. Vector produced 13/14 and 6/6. The missed question was “How long do I have to send it back?” This sample overlaps development prompts. It is a regression benchmark, not an independent model generalization study. See [full responses](../reports/answers.json).

## Reproduce

Use Python 3.12 and Node 24. Start with an empty local environment and a disposable database for the PostgreSQL check.

~~~sh
uv sync --frozen
npm ci
uv run ruff check app evals tests scripts
uv run pytest -q
npm run build
npx playwright install chromium
RULES_ONLY=1 npm test
RULES_ONLY=1 uv run python -m evals.run
RULES_ONLY=1 uv run python -m evals.extended
RULES_ONLY=1 uv run python -m evals.retrieval
RULES_ONLY=1 uv run python -m evals.answers
# Only with a disposable PostgreSQL DATABASE_URL
RULES_ONLY=1 uv run python -m scripts.check_postgres
~~~

See README for the checksum-pinned loopback model. Use EVAL_REPORT_PATH to retain independent runs. To measure Gemini, privately set GEMINI_API_KEY with RULES_ONLY disabled and run both evaluation modules. Never commit an .env file. This archive contains no provider credentials. No new Gemini pass rate or dollar cost is claimed. Provider quotas, live redeployment persistence and the actual deployed revision require separate verification. Check /api/health for the release SHA and policy_integrity after deployment.

## Measured results

- [137 Python tests passed](../reports/release/pytest.txt) with one upstream deprecation warning. Ruff passed. [TypeScript and Vite build](../reports/release/build.txt) passed.
- [PostgreSQL 16.2](../reports/release/postgres.txt) returned Reconciled on all four concurrent PL-1003 requests. Two different proposal keys for PL-1007 yielded one Completed and one Expired. After a forced database restart the only new receipts were one for 21999 cents and one for 8995 cents.
- [Required rules](../reports/rules/latest.json) passed 15/15, with 3/3 in each group. [Extended rules](../reports/rules/extended-current.json) passed 41/41. The additional 26 include twenty more order fixtures and six additional queries, so the extended memory group contains many single-turn calculations.
- [First Qwen run](../reports/release/qwen-first.json) and [repeat](../reports/release/qwen-repeat.json) each passed all 15 required tickets. Both had 3/3 per group, zero provider errors, zero assertion failures and no skipped or unattempted cases. These runs started before the final check for a suppressed shipment update. The model, routing and prompts were unchanged by that guard. The additional financial regression uses a SQLite trigger to suppress the update and now verifies no payment.
- Qwen3-1.7B Q4_K_M ran locally through llama.cpp build 13816 with two threads. Measured ticket p50/p95 were 6241/54273 ms and 7627/28728 ms respectively. Provider-reported tokens were 4780 and 4775 total, or 318.7 and 318.3 per ticket. Durations include chat processing and tool lookups, with separate settlement timing. They exclude human review and transport to the UI. At 15 cases p95 is the maximum. Builds and other tests shared the machine. These figures do not predict hosted Gemini latency. No operator pricing was supplied.
- The two CLI runs used independent temporary SQLite files, one fresh desk per case, the same fixtures and the same model configuration. Run both commands below after starting scripts/local-model.sh and leaving RULES_ONLY unset. Each report contains the inputs, expected values, checked responses, tool events and ledger summaries.

~~~sh
EVAL_REPORT_PATH=reports/release/reproduction-1.json uv run python -m evals.run
EVAL_REPORT_PATH=reports/release/reproduction-2.json uv run python -m evals.run
~~~

## Browser checks

[All seven local Chromium journeys passed](../reports/release/browser.txt). The [earlier run](../reports/release/browser-before.txt) failed because a finished 15/15 evaluation still showed “attempted”. The dashboard now shows “completed” for finished runs without provider errors. Incomplete runs retain the attempt count, provider error count and remaining cases. The assertion was unchanged.

The [extra local browser test](../reports/release/transport.txt) suppressed a successful approval response and reloaded the ledger. There was one approval request and one new receipt. It also checked blank input, rapid Enter, Escape and document widths at 360, 768 and 1366 pixels. To reproduce, run the built server at 127.0.0.1 port 3091 in rules mode on a disposable SQLite database, then run `node scripts/browser-extra.mjs` with system Chromium installed at /usr/bin/chromium.

The extracted archive successfully built using the frozen Python and npm locks with cached downloads. The workflow under .github/workflows is supplied for GitHub Actions. Its hosted execution is unverified.

## Final model-backed extended run

[Qwen extended report](../reports/release/qwen-extended.json) ran after the shipment guard change. It passed 41/41 on identical inputs and expected results to the rules run. Conflicts 5/5, memory and arithmetic 25/25, chaos 3/3, abstention 4/4, injection 4/4. Zero provider errors, assertion failures or skipped cases. The 15 required cases are included. The local model was configured for the whole run. Deterministic safety filters can handle a turn without inference.

Ticket p50 was 3272 ms and p95 was 11211 ms. The provider reported 10640 tokens across 40 tickets with usage metadata. Missing usage remains null. No verified billed price was available. The executor was timed separately for three approved settlements.
