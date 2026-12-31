# Proofline · OpsLedger verification notes

These are historical measurements. Current local regression evidence and open deployment checks are in [STABILIZATION.md](STABILIZATION.md).

**What happens if four people approve the same refund at once?**

In six local PostgreSQL tests, four requests arrived for the same proposal. Each run produced exactly one new receipt. Getting there took two attempts. The first version of the locking code deadlocked when the database tried to check a receipt’s foreign key.

This review started with revision `4be584e`. It covers the fixes made locally and a separate check of the [public workspace](https://prooflineopsledger.vercel.app/workspace). The two versions differed. See the [implementation audit](IMPLEMENTATION_AUDIT.md) for later checks.

## Latest hosted dialogue run before the routing fix

Gemini 3.1 Flash Lite passed 12/13 turns. The median was 880 ms and p95 was 1,297 ms. The ambiguous “Refund it” follow-up passed. A later comparison asking for estimates returned request mode. A separate replay of that conversation succeeded. The [implementation audit](IMPLEMENTATION_AUDIT.md) describes the local change and the remaining deployment checks.

## How the refund flow held up

The backend already calculated refunds in cents, required a confirmation click and stored a receipt key for each payment. The tricky part was keeping those guarantees when an approval and a recovery attempt reached the same order together.

In [operations.py](../app/operations.py), switching to PostgreSQL’s `FOR NO KEY UPDATE` let the database check the receipt’s foreign key while competing approvals still waited their turn. All six receipts kept their original IDs and amounts after a database restart. During recovery, a caller could briefly see a cancellation in progress before the final receipt appeared.

The SQLite tests covered two other ways a refund could be submitted twice. One sent eight requests with the same key. The other used two separate proposals for the same order.

The backend also checks proposal IDs, expires old requests during recovery and flags inconsistent purchase or delivery dates for review. These changes required no database migration or new dependencies.

## What changed in the conversation

A short correction can change the entire ticket. If a customer gives an incomplete replacement ID, falling back to the previous order could put the wrong refund in front of the operator.

- **Order changes.** [The agent](../app/agent.py) asks for clarification when a message mixes valid and malformed IDs. It can also pick up an ID in a short reply. Asking why an estimate changed leaves the ticket read-only.
- **Policy questions.** The agent handles hypothetical defects separately from verified order facts. It adds a second policy passage only when the customer asks a second question.
- **Provider outages.** With no credentials configured, the workspace identifies the local English rules planner. It uses the same tools and approval checks. If a configured provider fails, the ticket goes to review.
- **Evidence and privacy.** The verifier rejects unsupported time claims. New execution traces strip identifying order fields from nested data. Older stored traces remain unchanged.

The workspace now shows eligibility and payment status from the server, labels imported refunds and announces the outcome of an action. The orders and refunds tables stay read-only.

## Planner comparison on the required tickets

Both planners used the same orders, tools and eligibility rules. Each passed all three tickets in each of the five groups.

| Planner and report | Passed | Median per ticket | 95th percentile | Total tokens |
|---|---:|---:|---:|---:|
| [Qwen3-1.7B](../reports/latest.json) | 15/15 | 2,571 ms | 6,408 ms | 4,775 |
| [Local rules](../reports/rules/latest.json) | 15/15 | 4 ms | 309 ms | No provider calls |
| [Qwen3-1.7B extended](../reports/extended.json) | 35/35 | 2,171 ms | 4,692 ms | 8,947 |
| [Local rules extended](../reports/rules/extended.json) | 35/35 | 3 ms | 11 ms | No provider calls |

The extended suite reuses the original 15 tickets and adds 20 order checks. The extra cases test more business rules, but they tell us little about how either planner handles unfamiliar wording.

These timings come from small local runs and exclude human approval time. Machine load affected the results. The token counts alone don’t establish a dollar cost.

### How to repeat the comparison

Run `uv sync --frozen` from the repository root. For local rules, use the following commands.

```sh
RULES_ONLY=1 uv run python -m evals.run
RULES_ONLY=1 uv run python -m evals.extended
```

For Qwen, start `bash scripts/local-model.sh` in another terminal. Once the model is ready, run the same commands without `RULES_ONLY=1`. Save the existing reports first if you want to compare runs.

The original checkout failed both suites without provider credentials. With the checksum-verified local Qwen model running, the original code passed [15/15](../reports/qwen-original/latest.json) and [35/35](../reports/qwen-original/extended.json). Some extended explanations varied between runs.

### Could the tests catch a wrong refund?

In an isolated copy, changing case 4’s expected refund from $89.95 to $0.01 made the runner report “Wrong tool or amount.” The score fell to 14/15 and the process exited with code 1. The committed test still expects $89.95.

The runner also checks which policy sections appeared, whether a reply repeated an untrusted customer note and whether an inquiry unexpectedly created an approval request.

## Which search method worked best?

The [retrieval benchmark](../reports/retrieval.json) used the same 20 questions for each method.

| Method | Correct section ranked first | Correct section in the top five |
|---|---:|---:|
| Keyword search | 17/20 | 18/20 |
| Character trigram vectors | 17/20 | 20/20 |
| Weighted rank fusion | 18/20 | 20/20 |

Combining the rankings put the correct section first on one extra question. Two questions still needed a result farther down the list. That’s why the execution trace shows several ranked sections and their scores.

## What happened on the public workspace?

At the time of this review, the stable URL opened without a login. Two preview URLs redirected to Vercel authentication. The public workspace reported PostgreSQL, Gemini 3.1 Flash Lite and 30 sample orders.

In a fresh session, the agent asked for an order ID when the customer described a problem. The next few turns tested how it handled a change of subject.

| Customer action | Observed response |
|---|---|
| Requested a refund for PL-1007 | Proposed $89.95 |
| Asked why the amount was lower | Explained $89.95 without opening another proposal |
| Switched to PL-1009 | Recalculated the refund as $48.60 |
| Asked about PL-1010 | Found an existing refund and stopped |

No one approved a payment during this check. The ledger kept its four imported refunds. The hosted approval and recovery path still needed a separate test.

The policy preset cited A1 before R2. PL-1004 triggered an injection warning, PL-1003 produced a cancellation proposal and PL-1002 recovered after two retries. A cross-site request returned HTTP 403. The browser test needed a certificate override for the workspace proxy. The HTTP checks used normal certificate verification.

### Earlier Gemini run

The hosted dialogue run passed **10 of 13 turns** on this earlier release. “I want my money back please” triggered clarification. A hypothetical question about a broken item triggered an explanation. The final comparison returned HTTP 503.

Local regression tests covered the routing changes with controlled provider responses. The hosted dialogue suite used different prompts from the 15-ticket comparison above. A new live run is needed to see how Gemini handles those turns after deployment.

## Build and browser checks

The original checkout had duplicate test module names. Running the main test directory directly gave 63 passing tests. After narrowing test discovery and adding regression coverage, 78 Python tests passed with one Starlette/AnyIO deprecation warning. Ruff, TypeScript and the Vite build passed.

Four Chromium tests covered the initial support workflow, including approval, refusal, receipt refresh, history and recovery after a failed request. A later design revision expanded that to six tests. They checked navigation, theme persistence, reduced motion and layouts from 320 to 1,440 pixels wide. Toggling Chaos Mode alone sent no chat or approval request.

The sky-themed cover later replaced the paper illustration. Its shortcuts lead to orders, case steps and saved evaluations. That update left the API and approval flow unchanged.

## Checks to repeat after deployment

- Open the repository and the stable workspace while signed out.
- Run the dialogue suite against the deployed planner and record any failed turns.
- Have an operator approve the synthetic timeout scenario and verify that exactly one receipt appears.
- Reopen the same desk after a redeployment and check that the receipt ID and amount are unchanged.
