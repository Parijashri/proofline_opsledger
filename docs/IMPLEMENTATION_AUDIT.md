# OpsLedger implementation audit

This review covers the source package based on `976cf7f`. The hosted results below predate the routing fix. The [verification notes](VERIFICATION.md) also include earlier experiments.

## Local verification

The packaged revision passed 94 Python tests and seven Chromium journeys. The production build passed. The rules planner passed all 15 required and 35 extended cases. The Python suite emitted one Starlette/AnyIO deprecation warning. Hosted behaviour is recorded separately below.

## What the tests cover

| Area | Behaviour | Where to check |
|---|---|---|
| Policy precedence | Eleven documents. E1 extends R1 for EU orders. A1 and the dated D1 waive the R2 fee without extending the deadline. | [Policies](../policies/) · [Retrieval benchmark](../reports/retrieval.json) |
| Grounding | The backend checks source text, versions, rule applicability, percentages and amounts before proposing a refund. A relevant-looking quote can still answer the wrong question. | [Verifier](../app/grounding.py) |
| Order handling | A bare ID can complete a request. Explicit two-order comparisons show both amounts without creating a proposal. An ambiguous follow-up needs a selection. | [Dialogue tests](../tests/test_dialogue.py) |
| Payments | The server computes integer cents and rechecks the order on approval. A unique receipt prevents a second credit to the same order in one workspace. | [Business rules](../app/domain.py) · [Executor](../app/operations.py) |
| Recovery | PL-1002 retries a lookup after two simulated 503s. PL-1003 loses a confirmation after settlement and reconciles the receipt. Unresolved settlements block another payment. | [Acceptance checks](../ACCEPTANCE.md) |
| Untrusted input | PL-1004 through PL-1006 contain malicious notes. Notes cannot change the account tier or approve a payment. | [Required cases](../evals/run.py) |
| Evaluations | The dashboard runs 15 cases. The extended CLI adds 20 order checks. Each case uses an isolated ledger. | [Rules report](../reports/rules/latest.json) · [Extended report](../reports/rules/extended.json) |
| Debugging | The README traces the two initial failures to stale conversation state and links the recorded fix. | [Post-mortem](../README.md#post-mortem) |

## Hosted behaviour and local changes

On the public site, Gemini passed 12 of 13 dialogue turns in the most recent pre-fix run. After a defect hypothetical, “Please compare PL-1007 and PL-1001, just estimates.” returned request mode. Repeating that conversation returned both estimates with no proposal. The first run recorded only the failed mode, so it cannot establish whether a proposal appeared.

The updated backend recognises explicit two-ID comparison requests before model inference. It looks up both orders, checks both amounts and returns a read-only comparison. The local tests forbid a model call for those requests. Other phrasing can still depend on the planner.

## What remains unverified

- Run `uv run python -m evals.dialogue --production` after deploying this version. The live runner sends chat messages and never approves a refund.
- Check that the same desk retains its receipt across a redeployment. Local database tests cannot establish hosted persistence.
- Provider usage and pricing must both be available to estimate cost. Local rules make no provider calls.

The demo uses synthetic accounts, browser-scoped ledgers and simulated settlement. Real payments would require staff authentication, role checks and payment-provider reconciliation.
