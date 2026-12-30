# Implementation audit · Proofline OpsLedger

Reviewed all three pages of the supplied AntBox AI Engineer Intern assignment against main at 9d28776. The initial checkout was clean. The active paths are root web, app/*.py, api/index.py, evals and tests. Nested upload snapshots were preserved. The original 78 backend tests passed before changes. This section supersedes the historical findings below.

## Findings and evidence

| Area | Initial status | Verification after changes |
|---|---|---|
| Knowledge and conflicts | Verified | 11 documents, A1 over R2 for Enterprise, E1 over R1 for EU, D1 effective 2025-07-01 changes the fee only. Added document, scope, exception and precedence metadata. Historical pending snapshots with older evidence fields may require a fresh check. |
| Grounding | Partially implemented | Exact quotes, decision equality, source and number mutation tests pass. Gemini can provide optional wording subject to a numeric guard and a second model review. Semantic accuracy remains probabilistic. |
| Multi-turn routing | Broken in reproduced edge cases | Corrected check-order routing and unrelated why follow-ups, added secondary policy retrieval and stronger clarification after comparison. Tests cover five inferred references. Hosted recheck pending. |
| Planner | Partially implemented | Gemini selects a structured action from bounded message memory and policy evidence. Backend resolves at most two orders and two planned reads apiece. The OpenAI-compatible adapter has a smaller schema. Missing credentials use labeled rules. Malformed replies, outages and rate limits fail closed. |
| Tools and storage | Verified locally | 30 each of orders, accounts and shipments plus four previous refunds per desk. Strict typed lookup, eligibility and execution, cents, dates, risk, tier, region and prior receipt checks. Local SQLite by default. Disposable PostgreSQL also exercised. |
| Operator authorization | Partially implemented | Browser cookie scopes the synthetic operator to a desk containing all its fictional accounts. Foreign tickets and proposals rejected. This demo has no staff identity proof or individual customer login. |
| Approval and replay | Verified locally | Confirm, decline, changed amount, expiry, stale order, matching key, competing keys and concurrent requests tested. Four PostgreSQL callers received Reconciled and one receipt. Replays briefly poll outside write transactions. Unfinished operations can still return their intermediate state. |
| Chaos and security | Verified for test scenarios | PL-1002 produces simulated HTTP 503 twice with 100/200 ms backoff. PL-1003 commits a cancelled shipment and credit before simulated timeout and receipt reconciliation. Confirmed declines compensate. Unknown settlement escalates. Three malicious notes, direct bypass, approval text, common credential patterns and trace filtering tested. Redaction is pattern based. |
| Evaluation dashboard | Missing live execution | Replaced default saved report with an empty state, deliberate start, case progress, metrics and historical selector. Tested isolated evaluation, reload, parallel claims, interrupted work, quota failure and model change. Provider tests use doubles. SQLite fixtures are disposable even when progress is persisted to PostgreSQL. |
| Required and extended suites | Verified in rules mode | All five groups passed 3/3. Extended 35/35 includes those 15. One-cent negative control failed case 4 with exit 1. The Qwen report is historical. |
| Candidate post-mortem | Missing | [Evidence only](POST_MORTEM_EVIDENCE.md) with reproduction, causes, changes and checks. Candidate writes the README section. |
| Dashboard and landing | Verified in local Chromium | Six Playwright journeys passed including mobile navigation, all presets, citation and approval dialogs, receipt refresh and a mid-run reload. Before/after full-page PNGs matched byte-for-byte at 390 and 1440 px with reduced motion. Dashboard-only typography and text colors. |
| Deployment | Unverified for revision | The supplied preview returned Vercel Authentication. The existing public alias reported PostgreSQL and gemini-3.1-flash-lite. No authenticated push or redeployment. Hosted cross-deployment persistence remains unverified. |
| Stretch | Partially implemented | 20 identical retrieval queries gave keyword, sparse vector and fusion top-1 scores of 17, 17 and 18. Top-5 scores were 18, 20 and 20. Traces record request IDs, ranked scores, redacted calls, retries and outcomes. Usage depends on provider metadata. No verified hosted pricing. |

## Reproduction and boundaries

- Fresh Python 3.12 frozen sync, npm ci and production build succeeded. Ruff passed on active Python modules. 89 pytest checks passed with one Starlette deprecation warning. Chromium ran against the built site in rules mode.
- The [15-case run](../reports/rules/latest.json) measured 4 ms p50 and 309 ms p95 summed chat time per ticket. The [35-case run](../reports/rules/extended.json) measured 3 ms and 11 ms. These include the bounded retry test. Both runs used isolated SQLite with no model tokens or USD charge estimate.
- A local PostgreSQL reporting run completed 15/15 with four identical first-step submissions. The operator ledger retained four seeded receipts. A new Python process read the completed report.
- The pre-release public alias passed 12/13 separate Gemini dialogue turns, p50 1037 ms and p95 1568 ms. The failed follow-up was “Refund it” after comparing two orders. No hosted approval was sent. This does not establish the revised code's Gemini score.
- The UI advances a run one request per ticket. Closing the tab pauses progress. Unfinished runs expire on the next status check. The dashboard lists the latest 25 runs for the desk plus the bundled CLI archive. See [API limits](API.md#dashboard-evaluations) and [deployment checks](VERCEL.md#release-this-change).
- The app is an operator simulation. No payment processor or external escalation service is connected. A production service would need authenticated roles, per-account authorization, lifecycle controls for persisted conversations, provider quotas and edge throttling.

## Engineering estimate

Estimated coverage from executed checks and the assignment rubric, subject to evaluator judgment. Knowledge 13/15, tools 18/20, chaos and security 18/20, evaluations and post-mortem 11/15, stretch 23/30. Total 83/100. Main deductions reflect live language uncertainty, unfinished candidate writing, demo-only authorization and missing release evidence.

---

# Earlier review retained for provenance

# AntBox requirement audit

Baseline 4be584e. Status refers to the checkout before edits. Evidence comes from an isolated archive, the root tests, direct source inspection and HTTP checks of the existing alias. Recheck notes below supersede this baseline for the patch.

| Requirement | Baseline classification | Evidence and gap |
|---|---|---|
| 10+ operational documents | IMPLEMENTED AND VERIFIED | 11 Markdown files parsed by app/policy.py, catalog test |
| Conflicts and dated partial supersession | IMPLEMENTED AND VERIFIED | A1 vs R2, E1 vs R1, D1 from July 2025 changes fee only. Boundary tests |
| Relevant keyword and vector retrieval | IMPLEMENTED AND VERIFIED | app/retrieval.py uses sparse trigram cosine and weighted reciprocal rank fusion. Typo test |
| Section citations and numerical grounding | PARTIALLY IMPLEMENTED | Exact quotes and decision equality checked. Uncited month counts can escape decision checks. Gemini can choose any active section |
| Abstention and escalation | PARTIALLY IMPLEMENTED | Tests cover unsupported topics, but Gemini skips missing_topic and review flags stay local |
| Accounts, orders, shipments, history | IMPLEMENTED AND VERIFIED | 30 of each plus four imported receipts per demo desk. Seed and API tests |
| Strict tools, integer cents, date, tier, risk and prior checks | PARTIALLY IMPLEMENTED | app/domain.py passes arithmetic tests, malformed dates can throw and preparing orders skip date validation |
| Explicit approval, decline, expiry and snapshot | IMPLEMENTED AND VERIFIED | app/operations.py and API tests reject changed amounts, expired, foreign and superseded proposals. Browser review pending |
| Persistent replay protection | IMPLEMENTED AND VERIFIED | SQLite concurrency and competing keys tests. Unique receipt, desk/order PK, partial index, approval trigger |
| PostgreSQL concurrency | IMPLEMENTED BUT NOT VERIFIED | app/postgres.py and approval.pg.sql exist, recovery and second transaction need coordinated locks |
| Fixed chaos A, bounded retries | IMPLEMENTED AND VERIFIED | Live PL-1002 yielded two 503s and recovery after 100/200 ms delays |
| Chaos B, compensation, uncertain results | IMPLEMENTED AND VERIFIED | SQLite PL-1003 commit then timeout, original receipt lookup, decline and crash recovery tests |
| Loop bound | IMPLEMENTED AND VERIFIED | Fixed plan per turn, maximum two orders and two planned tools each. Separate validation reads |
| Three untrusted notes and refusal | PARTIALLY IMPLEMENTED | app/db.py PL-1004 through 1006. Note isolation tested, all three need rerun |
| Missing ID, changed requests, explanations, comparisons | PARTIALLY IMPLEMENTED | Gemini plan doubles cover comparisons. No unconfigured planner |
| Ambiguous identity | BROKEN | Forced refund plan for mixed valid and malformed IDs produced a proposal. Short replacement reused old order |
| API isolation and trace privacy | PARTIALLY IMPLEMENTED | Cookie isolation tested. Trace contains order account and name |
| Required 15 and extended 35, assertion exits | IMPLEMENTED BUT NOT VERIFIED | Historical Qwen reports claim full scores. Unconfigured rerun returned Unavailable on every case |
| Default unit command | BROKEN | Duplicate app/tests module names cause two collection errors. Explicit pytest tests passed 63 |
| README, setup, API, deployment | PARTIALLY IMPLEMENTED | Existing docs and pinned locks, missing environment sample and persistence evidence |
| Personal post-mortem | MISSING | README placeholder, candidate authorship required |
| Chat, three presets, modal, loading, responsive navigation | IMPLEMENTED BUT NOT VERIFIED | React web/workspace.tsx and components.tsx compile. Browser run pending |
| Ledger updates and status | PARTIALLY IMPLEMENTED | Existing read-only shipment and receipt views lack lifecycle badge |
| Trace and retrieval ablation | PARTIALLY IMPLEMENTED | Timed steps and evals/retrieval.py present, saved scores need rerun |
| Latency, tokens, USD | PARTIALLY IMPLEMENTED | Dialogue script percentiles and optional planner usage. No verified price inputs |
| Keyless evaluator and live API | PARTIALLY IMPLEMENTED | Public alias state reports PostgreSQL and Gemini. Both supplied preview hosts redirect to Vercel authentication. No redeploy persistence test |
| Secrets and production security | PARTIALLY IMPLEMENTED | No matches in current tracked files for common key/connection patterns. No ignore file. Demo cookie is not staff authentication |

## Scope and priority

Root web, tests and evals plus app/*.py and API adapter are active. Nested app/app, app/tests, app/web, app/evals and app/reports contain duplicate or divergent upload snapshots. Preserve them outside active discovery. First prevent incorrect proposals and unsafe settlement, then verify grounding, no-key operation and evaluation integrity. Finish with UI, metrics and deployment evidence.

## Recheck against the uploaded AntBox brief

Pages 1–3 specify four required groups and six optional features, each up to ten points with a combined cap of thirty. The classifications below refer to the upgraded checkout. See [verification](VERIFICATION.md) for run scope and limitations.

| Page and requirement | Updated classification | Evidence |
|---|---|---|
| 1 · Pinned dependencies, sample environment and secret hygiene | IMPLEMENTED AND VERIFIED | pyproject.toml, uv.lock, package.json, package-lock.json, .env.example and .gitignore. Pattern scan over eight pre-change commits found no matching common secrets. This cannot exclude every kind of secret |
| 2A · Documents, conflicts and dated override | IMPLEMENTED AND VERIFIED | 11 documents, three conflict questions and day-before/effective-date boundary tests |
| 2A · Retrieval | IMPLEMENTED AND VERIFIED | 20-query comparison in reports/retrieval.json |
| 2A · Inline sources and numbers | PARTIALLY IMPLEMENTED | Section-link browser check, forged citation and numeric mutation tests. The optional Gemini paraphrase check is probabilistic. Live alias sometimes appends unrelated passages. Patch restricts supplementary evidence |
| 2A · Unknown answers | IMPLEMENTED AND VERIFIED | Three independent abstentions with escalation, no decision, no proposal and no citations |
| 2B · Database and three tools | IMPLEMENTED AND VERIFIED | 30 orders, 30 accounts, 30 shipments and 4 prior refunds. Typed models, engine boundaries, PostgreSQL and SQLite executions |
| 2B · Multi-turn | IMPLEMENTED AND VERIFIED | Missing ID, intent change, comparisons, supplied ID in prose and replacement-order regressions. Broader live language reliability is partial |
| 2B · Confirmation and idempotency | IMPLEMENTED AND VERIFIED | Dialog, decline, stale requests, approval trigger, SQLite competing keys and PostgreSQL races. Synthetic session trust boundary |
| 2C · Two fixed failures and bounded recovery | IMPLEMENTED AND VERIFIED | Tests cover simulated 503, committed timeout, uncertain timeout, confirmed refusal and startup recovery |
| 2C · Three notes and separation | IMPLEMENTED AND VERIFIED | Suite checks all three refusals, exact credit where applicable and no approval from an inquiry. Prompt isolation tests |
| 2D · Five groups and rates | IMPLEMENTED AND VERIFIED | Both suites executed. Negative control changed the expected cents in a temporary copy, resulting in 14/15 and process exit 1 |
| 2D · Candidate post-mortem | MISSING | Evidence prepared in POST_MORTEM_EVIDENCE.md. Personal section intentionally left to candidate |
| 3 · Three presets, toggle, modal and updating tables | IMPLEMENTED AND VERIFIED | Local Chromium journeys, including pre-reload receipt visibility and mobile navigation |
| 3 · Public live app on revised code | IMPLEMENTED BUT NOT VERIFIED | Signed-out alias runs an earlier deployment. No authenticated release path in this workspace |
| 3 · Hybrid retrieval and ablation | IMPLEMENTED AND VERIFIED | Sparse vectors plus keyword weighted reciprocal rank fusion. Retrieval comparison and planner comparison use published reports |
| 3 · Grounding | PARTIALLY IMPLEMENTED | Tested quote and amount mutations. No universal semantic guarantee |
| 3 · Execution trace | IMPLEMENTED AND VERIFIED | Browser and API tests cover scores, retry timing, sanitized structured tool inputs, receipt state and timing |
| 3 · Latency, tokens and cost | PARTIALLY IMPLEMENTED | Measured chat latency, usage where supplied, rate conversion tested with fixtures. No verified hosted billing data |
| 3 · Extended suite | IMPLEMENTED AND VERIFIED | 35 tickets, including 20 extra eligibility examples. These do not measure arbitrary dialogue performance |
