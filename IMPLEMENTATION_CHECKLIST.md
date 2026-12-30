# Repository guide

| Question | Start here | Regression coverage |
| --- | --- | --- |
| Where do policies come from? | policies/, app/policy.py, app/retrieval.py | tests/test_policy.py, evals/retrieval.py |
| What can the model decide? | app/model.py, app/agent.py, app/grounding.py | tests/test_evidence.py, evals/run.py |
| Who calculates the refund? | app/domain.py | tests/test_domain.py |
| What prevents duplicate payment? | app/operations.py, app/schema.sql, app/approval.*.sql | tests/test_operations.py, scripts/check_postgres.py |
| How are tickets isolated? | app/main.py, app/db.py | tests/test_api.py |
| How does Vercel route a ticket? | vercel.json, api/index.py | tests/test_api.py |
| What does the operator see? | web/workspace.tsx, web/components.tsx, web/Trace.tsx | tests/journey.spec.ts |

See [the deployment checklist](ACCEPTANCE.md) for public testing and [the evaluation reports](reports/latest.json) for local evidence.
