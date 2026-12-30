# Acceptance matrix

Verified locally with Qwen3-1.7B, SQLite, PostgreSQL 17 and Chromium. The [run log](reports/verification.txt) contains observed test summaries. Case numbers below refer to [the final live report](reports/latest.json). Deployment checks remain separate.

| Requirement | Implementation | Test and evidence | Observed result | Remaining issue |
|---|---|---|---|---|
| Dedicated landing, brand, mobile navigation and reduced motion | web/main.tsx, brand.tsx, style.css | Desktop and phone inspection, tests/journey.spec.ts | Passed locally | Owner visual sign-off |
| Workspace, real metrics, search, filters, settings, order details | web/workspace.tsx, components.tsx, app/main.py | Browser journeys 1 and 3 | Passed | Public smoke test |
| Ten policies, sections, dates, two conflicts, partial addendum | policies/, app/policy.py | tests/test_policy.py, cases 1–3 | 11 documents, 3 conflicts resolved | None locally |
| Keyword search, inline evidence, abstention and escalation | app/policy.py, agent.py, web/components.tsx | Cases 1–3 and 10–12, browser citation opening | 6/6, inspectable evidence | Sparse character vectors complement keyword search |
| Database, reproducible seeds and prior history | app/schema.sql, db.py, postgres.py | tests/test_domain.py, scripts/check_postgres.py | 30 orders, 30 accounts, 30 shipments, 4 refunds per ledger | Public DB connection |
| Three typed business tools and backend money calculations | app/domain.py, operations.py | Domain boundary, prior refund and rounding tests, cases 4–6 | Passed | None locally |
| Real model, context, changed requests, separate tickets, missing ID | app/model.py, agent.py | Cases 4–6, tests/test_api.py, browser journey 2 | 3/3 with live Qwen | Hosted model unverified |
| Exact approval, decline, recheck, transaction, uniqueness, concurrent clicks | app/operations.py, approval.pg.sql, approval.sqlite.sql | tests/test_operations.py, PostgreSQL concurrent approval check | One refund across four simultaneous Postgres requests | Demo ledger only |
| Chaos switch, fixed 503, bounded backoff and loop cap | web/workspace.tsx, app/agent.py, operations.py | Case 7 and browser journey 2 | Two retries, then recovery. One inference and at most two read tools per turn | None locally |
| Cancellation, timeout, reconciliation, compensating restoration and escalation | app/operations.py | Cases 8–9, crash, rejection and uncertainty tests | One receipt, verified restored or escalated states | Simulated provider |
| Three malicious records, refusal and prompt isolation | app/db.py, agent.py, model.py | Cases 13–15 and HTTP tests | All refused, notes excluded from inference | None locally |
| Three presets, history, errors, approval modal, evaluation details and table updates | web/workspace.tsx, components.tsx | tests/journey.spec.ts | 3/3 Chromium journeys passed | Public smoke test |
| 15 executable evaluations, group rates, diagnostics, README | evals/run.py, reports/latest.json | uv run python -m evals.run | 15/15, 3/3 per group | Rerun to measure a different model |
| Two owner-written post-mortems | README.md | reports/initial.json cases 5 and 6, reports/context-fix.patch | Evidence saved | Owner must write both entries |
| Locked dependencies, seed, setup, architecture, API and secrets | uv.lock, package-lock.json, .env.example, docs/ | Fresh archive install, tests, production build, seed and secret scan | Passed locally | One dependency deprecation warning |
| Vercel routing and persistent storage | api/index.py, vercel.json, docs/VERCEL.md | Config schema validation and local ASGI rewrite test with secure cookie, Postgres and Qwen | Passed locally | Vercel deployment, hosted credentials and persistence through redeploy unverified |
| Public GitHub and public live site without login | docs/VERCEL.md | No external upload performed | Pending owner publication | Test both links in a private window |


## Additional verification

The embedded preview originally blocked frames and failed when session storage was unavailable. An isolated development flag permits framing and a partitioned cookie. Production retains its framing restriction. Chromium loaded the embedded landing page, created a session, opened a ticket and returned the two Enterprise policy citations. The production build was also checked in a standalone browser.

## Stretch evidence

| Requirement | Implementation | Test | Result | Evidence | Limitation |
|---|---|---|---|---|---|
| Hybrid search with fusion | app/retrieval.py, app/policy.py | 20 labeled queries | 18/20 first, 20/20 top five | reports/retrieval.json | Small in-domain comparison using sparse TF-IDF vectors |
| Unsupported claim blocking | app/grounding.py | Altered evidence, numbers, source removal, unsupported claims | Tampering rejected and routed to review | tests/test_evidence.py | Strict quotation and rule validation, relevance still depends on retrieval |
| Inspectable trace | web/Trace.tsx, app/trace.py, app/operations.py | Inspect retrieval scores and completed executor in Chromium | Passed · scores, JSON, timing and settlement inspected | tests/journey.spec.ts, reports/verification.txt | Keys and untrusted notes intentionally excluded |
| 35 agent cases | evals/extended.py | Mandatory cases plus 20 new seeded order requests | 35/35 passed | reports/extended.json | Local model |
| End-to-end ablation and cost study | — | Not run | No claim | — | Retrieval benchmark compares rankings only |
