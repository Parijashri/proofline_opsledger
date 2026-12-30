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
