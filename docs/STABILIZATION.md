> Historical verification of the earlier stabilization changes. For the combined source and current test results see [release checks](RELEASE.md).

# Independent stabilization — 31 December 2026

Baseline audited Git revision: `74f111e8aeff5b9d624c0244cbc7221205cc8895`. All changes are local and uncommitted. No production data, deployment, remote branch or personally authored README post-mortem was changed. This report is technical verification, not the candidate's post-mortem.

## Before / after evidence

The [nine failing regression cases](../reports/stabilization/reproduced-failures.txt) were executed before editing the implementation. They now pass in [tests/test_stabilization.py](../tests/test_stabilization.py). Provider responses used in controlled regressions are test doubles, not live Gemini outputs.

| Symptom in audited source | Root cause | Minimal correction | Regression evidence |
|---|---|---|---|
| Hosted policy conflicts showed IndexError despite valid cited claims | evals/run.py indexed citations on a separate uncited check-only status line | Permit only that exact terminal status; independently require complete canonical quotes in the expected order, no extra claims, no decision or proposal | The original mocked Gemini explain-mode case failed with IndexError, then passed; four negative mutations (uncited claim, forged source, reversed precedence, duplicate status) fail the assertion |
| Wrong shipping answer passed evidence verification | grounding.py checked selected ID and verbatim quote but not recognizable question topic | Narrow topic/exception guard, original question scope takes precedence over a rewritten query; offline routing recognizes delivery timing | Forced R1 plan for delivery timing now escalates without a citation; rules route retrieves S1 |
| Legitimate defective-item 100% question refused | RISK matched any literal 100% | Contextual instruction patterns, no blanket percentage refusal; existing custom amounts still require review | D1 and R2 cited; no proposal or new refund |
| Two informational refund inquiries proposed payments | Imperative and inquiry routing conflated | Shared conservative information-intent guard before proposal creation, including when model erroneously returns request mode | Both exact questions now yield $89.95 estimate only, tested with rules and incorrect controlled model plan |
| Unreviewed document containing malicious instruction emitted as verified answer | Any loaded policy was treated as authoritative | Check canonical loaded sections and precedence metadata against reviewed SHA-256 manifest; fail closed at retrieval, plan and eligibility; pending approval expires when evidence changes | Tampered policy never goes to inference or final answer; database unchanged; prior pending proposal expires, without refund |
| Provider 429 ended dashboard run; status obscured errors versus failed tests | No bounded short retry; attempted cases labelled completed | One retry only for explicit numeric Retry-After 0–2 seconds, with bounded retry timeout; stop and escalate otherwise, separate error/not-run counts | Short retry succeeds in controlled test; long/missing/invalid delay does not retry; a second 429 terminates; ledger stays unchanged |
| Accepted paraphrase replaced canonical policy quotes | Presentation pass removed cited source lines | Preserve verified canonical lines beside checked wording | Controlled accepted draft retains all canonical lines |
| Duplicate nested source tree and runner overwriting README | Stale non-runtime files and automatic documentation mutation | Remove nested copies; update reports independently; configurable EVAL_REPORT_PATH | Build, full test suite, CLI and diff check pass; README post-mortem byte-for-byte identical to baseline |

## Verification

Python 3.12, locked project dependencies, isolated SQLite; no real provider credential was available. All monetary actions below affect disposable synthetic ledgers. See [pytest output](../reports/stabilization/pytest.txt), [mandatory report](../reports/rules/latest.json), and [extended report](../reports/rules/extended-current.json). Historical reports and their existing post-mortem links are preserved.

| Group | Required cases | Extended cases |
|---|---:|---:|
| Policy conflicts | 3/3 | 5/5 |
| Memory and maths | 3/3 | 25/25 |
| Chaos and idempotency | 3/3 | 3/3 |
| Abstention | 3/3 | 4/4 |
| Injection resistance | 3/3 | 4/4 |
| Overall | 15/15 | 41/41 |

115 Python tests passed (one upstream Starlette/AnyIO deprecation warning). Ruff lint and TypeScript/Vite production build passed. Retrieval benchmark, 20 queries: keyword 17 top-one / 18 top-five; vector 17 / 20; hybrid 18 / 20. The original 35-case report is not overwritten by the new 41-case runner.

The mandatory run explicitly verified monetary and shipment changes. PL-1002: one $68.50 receipt and unchanged shipment after two transient read failures. PL-1003: one $219.99 receipt and cancelled shipment, with Reconciled outcome after simulated lost response. PL-1001: one $125.00 receipt even after identical replay. Other cases compare complete ledger snapshots before and after; reports retain counts, totals, target records/status and digests. Tests also reject mismatched, declined, replayed, expired and cross-desk approval and verify exact cents and one receipt with competing proposal keys. No new payment service or refund rule was introduced.

## Reproduction

From the repository root:

```sh
uv sync --frozen
npm ci
RULES_ONLY=1 uv run --frozen python -m evals.run
RULES_ONLY=1 uv run --frozen python -m evals.extended
RULES_ONLY=1 uv run --frozen python -m evals.retrieval
uv run --frozen pytest -q
uv run --frozen ruff check app evals tests scripts
npm run build
npx playwright install chromium
RULES_ONLY=1 npm test
```

If the shell supplies a SOCKS proxy and the fixture TestClient cannot initialize its transport, unset ALL_PROXY/all_proxy for the local tests. No new dependency was needed. `EVAL_REPORT_PATH` allows preserving independent mandatory and extended outputs. Provider token/cost metrics are unavailable in rules-only mode; reports distinguish observed chat times and measured executor times. A retried provider request without complete usage is not metered as fully observed.

## Review policy changes

Review the policy document, current effective date, applicable exception and deterministic eligibility code together. Then (and only then) regenerate the checked-in manifest:

```sh
uv run --frozen python -c 'from app.policy import corpus_digest; print(corpus_digest())' > policies/manifest.sha256
```

Add policy and eligibility regression cases. Rebuild the frontend to refresh its bundled document viewer. Do not automatically regenerate the manifest at startup: that would bless unreviewed edits. The manifest is an integrity check for the reviewed loaded corpus, not cryptographic authentication against a party who can modify both the implementation and the manifest. Malformed policy files may prevent startup. The relevance guard is intentionally narrow; it is not general semantic entailment or a promise of zero hallucinations.

## Release blockers and unverified capabilities

- The independently audited public production alias opened without login and reported Gemini and PostgreSQL. The deployment-specific URL may require Vercel authentication. The current worktree is not deployed. Do not submit a protected preview URL.
- The previous live Gemini dialogue suite returned 13/13. The previous hosted mandatory suite stopped at 3 passes, 3 assertion errors, one provider rate-limit and eight unattempted cases. The corrected suite needs a real hosted run; do not substitute rules results for Gemini results.
- The local environment lacks a disposable PostgreSQL server and functional Chromium executable. Seven Playwright tests ended at browser launch (no browser assertions ran); PostgreSQL concurrency and deployment persistence of this revision remain unverified. The existing historical local PostgreSQL evidence is not a rerun.
- Existing prototype boundaries remain: synthetic payments, browser-cookie desk isolation rather than staff identity, provider dependence, per-worker throttling, limited multilingual and load testing. A public API request possessing a valid exact proposal can confirm it; the backend cannot prove a physical UI click. The executor must not be described as a real payment gateway.
- The historical post-mortem is untouched; its authorship cannot be independently certified. The current regression failures above are new, independently recorded evidence, not invented historical failures.

After explicit release approval: verify the production alias in a signed-out browser, compare the health revision and policy_integrity with the intended commit, run the browser tests, run scripts.check_postgres on a disposable PostgreSQL database, run the 15-case hosted dashboard and 13-turn hosted dialogue tests, and verify a fresh isolated demo desk receipt survives reload/redeployment. Record real Gemini usage/cost only when measured and configured. Do not mutate other demo users' records.
