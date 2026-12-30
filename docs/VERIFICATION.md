> Historical verification from an earlier revision. See the [current audit](IMPLEMENTATION_AUDIT.md) for the latest checks.

# Proofline OpsLedger review

Base revision 4be584e. The assignment PDF permits coding assistance, requires the candidate’s own README post-mortem and caps optional credit at 30. The evaluation below concerns the code in this checkout. The existing public deployment was checked independently.

## A · Preserved implementation

The existing React/Vite support workspace, design system, ticket history, theme, source dialogs, presets, approval UI, JSON export, policy corpus, relational schema, Gemini and OpenAI-compatible adapters and local model script remain in place. The original backend already computed credits in cents and enforced the approval gate. It also simulated carrier and settlement failures, handled compensation and used persistent receipt keys.

## B and C · Findings and changes

| Files | Problem addressed and implementation |
|---|---|
| app/agent.py | Validation could accept a good ID beside a malformed one, or reuse a previous order after a short replacement. Clarify uncertain references, accept an ID in a short phrase, preserve estimates as read-only, recognize a missing-ID request and defect hypotheticals, and limit appended policy passages to explicit secondary questions |
| app/offline.py, app/model.py | Missing credentials made every chat unavailable. A clearly labeled English rules router uses the same typed tools and approval flow. Provider failures produce a review flag. Optional token and cost calculations require observed usage |
| app/domain.py | Validate purchase and delivery dates before cancellation or return. Flag invalid or inconsistent records rather than throwing or crediting |
| app/operations.py | Validate proposal UUID structure, retire expired pending requests during recovery and coordinate PostgreSQL settlement and recovery locks. The first lock revision deadlocked under concurrency. FOR NO KEY UPDATE permits receipt foreign-key checks while still serializing approvals |
| app/grounding.py, app/dialogue.py, app/trace.py | Reject more uncited time quantities. Record optional verifier usage. Strip identifying order fields recursively from new execution traces. Existing stored traces are not rewritten |
| app/main.py, web/api.ts, web/components.tsx, web/workspace.tsx | Server-derived eligibility and settlement badges, distinct imported refunds, explicit Chaos ON/OFF, simulation feedback, live outcome announcement and measured evaluation latency. Table is read-only |
| evals/run.py, evals/extended.py | Assert exact conflict sources and section metadata, no untrusted note echo and no approval on seeded inquiries. Avoid treating an empty secret as a leak. Aggregate ticket time, token use, optional cost and group rates |
| pyproject.toml, tests/conftest.py, tests/test_api.py, tests/test_regressions.py, tests/journey.spec.ts | Scope discovery to canonical tests, isolate provider settings, cover actual provider failure handling, context and date regressions, privacy, retry exhaustion, expiry, metering and attacks. Test real loading state with a request gate and check table refresh before reload |
| .gitignore, .env.example, README.md, docs/ | Exclude runtime files, document settings, deployment limits, API contract, audit and candidate evidence |
| reports/ | Keep archived evidence, independent reproductions and updated reports separate. No dependency or schema migrations |

## D · Checks performed

- Original checkout without credentials failed all 15 and 35 model cases. Root pytest encountered duplicate module names. Explicit pytest tests ran 63 passing tests. The original frontend built.
- Restored the exact checksum-verified Qwen3-1.7B Q4_K_M and llama.cpp build from scripts/local-model.sh on loopback. [Original-code required rerun](../reports/qwen-original/latest.json) scored 15/15 and [extended rerun](../reports/qwen-original/extended.json) scored 35/35. The original 15 case payloads matched the archived cases. Some extended explanation text changed across versions. Scores were reproducible. Historical authorship and execution provenance cannot be independently established.
- Updated Python suite passed 78 tests with one Starlette/AnyIO deprecation warning. Ruff passed on the active modules. TypeScript and Vite built. Four Chromium journeys passed, covering the three presets, approval and refusal, recovery, receipt refresh and persistence, history, responsive navigation, transport errors and saved-turn retry.
- SQLite tests race eight calls on one key and two different proposals on the same order. A temporary local PostgreSQL server ran scripts/check_postgres six times after the lock fix. Each run sent four approvals for a single proposal and checked exactly one additional receipt. All six distinct demo receipts survived a server restart with matching identities and amounts. Simultaneous callers may see the in-progress cancellation state until reconciliation.
- To check failure reporting, an isolated copy substituted one cent for the expected 8,995 in case 4. It reported “Wrong tool or amount”, 14/15 and exit 1. The committed expectations are unchanged.
- Retrieval ablation on 20 questions produced keyword 17/20 top-1 and 18/20 top-5, sparse vector 17/20 and 20/20, hybrid 18/20 and 20/20. [Full ranking data](../reports/retrieval.json).
- The 35-ticket suite includes the original 15 and 20 additional order checks. It is not 35 separate multi-turn conversations. The rules configuration tests the application without generative inference. A local model run measures the actual planner. The two planners share the engine, tests and seed. Performance samples are small, include local contention, exclude approval and do not predict hosted latency.

## E · Indicative scoring

These are engineering estimates, not awarded marks. The brief provides category totals, without a per-test grading formula.

| Category | Estimate | Evidence and uncertainty |
|---|---:|---|
| Knowledge | 13/15 | Three conflict checks, dated boundary and retrieval results. Open-ended relevance remains imperfect |
| Tools and rules | 19/20 | Both databases, exact cents, rechecks, concurrent settlement and approvals. Latest hosted version still needs verification |
| Chaos and security | 18/20 | Both failure modes, compensation, escalation and three seeded refusals. Live post-approval path untested |
| Evals and post-mortem | 10/15 | Assertions and group reports verified. No credit assumed for the unwritten personal section |
| Stretch | 27/30 | Strongest evidence is hybrid retrieval, trace and 35 cases. No extra points stacked for remaining features |
| Total | 87/100 | 60/70 required plus 27/30 optional. Public availability and candidate authorship can affect acceptance independently |

## F · Public deployment

Use [the public workspace](https://prooflineopsledger.vercel.app/workspace). The supplied preview hosts with deployment IDs dcz2j83xa and f2iw2i965 returned HTTP 302 to Vercel authentication on both root and health. The alias returned 200 for workspace, health, session and state without evaluator credentials. State reported PostgreSQL, gemini-3.1-flash-lite and 30 orders. No external database vendor or server secrets were inspected. A cross-site POST was rejected with 403. API responses did not advertise wildcard CORS. Headless Chromium reached the policy source after a test-only certificate override for the workspace proxy. HTTPX checks used normal certificate verification.

In a fresh public desk the exact unhappy-customer request prompted for an order. PL-1007 produced 8,995 cents and a proposal. Asking why retained the amount without a proposal. Switching to PL-1009 produced 4,860 cents. PL-1010 was already refunded and produced no proposal. The ledger remained at four imported refunds. Extra generic policy passages appeared on the live version, motivating the local secondary-question guard.

Public preset prompts produced A1 then R2, an injection warning for PL-1004, and a cancellation proposal for PL-1003. PL-1002 retried twice and recovered. No live approval was submitted. The existing Gemini dialogue command passed 10 of 13 planned turns. “I want my money back please” returned clarify, a broken-item hypothetical returned explain, and the last comparison returned HTTP 503. Local regression tests exercise the corrections with controlled provider responses. No claim is made that Gemini now passes those turns in production.

## G · Release and candidate work

The available GitHub API credentials returned 401. A dry-run push had no Git credentials. No Vercel deployment connector was connected. This checkout has not been published. The public URL above serves the previous version. Connect repository write access, publish the reviewed revision and check the same desk on the stable domain across a redeploy. Run the dialogue suite and the acceptance checklist again. Only a human should confirm the demo transaction. Verify both public links signed out.

Write the two post-mortem accounts in README.md using [the evidence draft](POST_MORTEM_EVIDENCE.md). Review the tool boundaries and trace before the live interview. The PDF specifies the KIIT submission form and a deadline of 31 December 2026 at noon IST.

## Planner comparison on the required tickets

| Configuration | Pass rate | p50 | p95 | Token count |
|---|---:|---:|---:|---:|
| [Qwen3-1.7B](../reports/latest.json) | 15/15 | 2,571 ms | 6,408 ms | 4,775 |
| [Local rules](../reports/rules/latest.json) | 15/15 | 3 ms | 306 ms | No provider calls |

All five groups scored 3/3 for each planner. Run the two configurations in separate checkouts or preserve reports before each rerun. Start scripts/local-model.sh for Qwen and use RULES_ONLY=1 for the other configuration. The controlled prompts cover routine cases. Matching pass rates do not imply comparable language understanding. The hosted Gemini trial used a different suite and an earlier release, so it cannot be compared directly. No dollar amount is inferred from local token counts.

The final [Qwen extended suite](../reports/extended.json) passed 35/35, using 8,947 reported tokens with p50 2,171 ms and p95 4,692 ms. The [rules extended suite](../reports/rules/extended.json) passed 35/35. An independent clean export passed the one-command rules evaluation using uv and the frozen lock. Report totals and group rates were recomputed from the individual cases.

## Final visual revision

The landing page now uses the original inline SVG in web/ProofPrint.tsx, the receipt mark in web/brand.tsx, cover composition in web/main.tsx and print styling in web/edition.css and web/grain.svg. web/workspace.tsx introduces open-ended prompts, visible planner identification and a short decorative Chaos Mode burst. This revision changed no backend files. No dependencies were added.

The final build passed. All six tests in tests/journey.spec.ts passed in Chromium, including cover navigation, both artwork destinations, theme persistence, layout bounds at 320, 390, 768, 1024 and 1440 pixels, and a check that the burst respects reduced motion and toggling alone sends no chat or approval. Screenshots were inspected in both themes.

## Sky desktop update

The latest landing page uses web/CaseFiles.tsx, web/sky.webp, web/main.tsx and web/edition.css. Its shortcuts open orders, the two relevant case steps and saved evaluations. index.html sets the browser theme color. The cover supersedes the earlier paper illustration. The workspace, approval path and API are unchanged in this pass. The upload archive omits inactive nested upload snapshots and the superseded illustration to stay within the GitHub browser upload limit.
