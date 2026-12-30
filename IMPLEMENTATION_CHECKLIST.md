# OpsLedger delivery checklist

The three-page AntBox brief governs acceptance. The owner controls creative sign-off and writes the post-mortem. Initial inspection found an empty Cloud workspace, no Git remote, no model secret and no provisioned public host. New repository initialized in /workspace/opsledger. React and TypeScript compile to static assets served alongside FastAPI. SQLite is local. Vercel uses persistent PostgreSQL. The model selects operations through a private API. Python owns money and writes.

| Phase | Scope | Files | Status |
|---|---|---|---|
|1|Read all pages, inventory repository, runtime and deployment|IMPLEMENTATION_CHECKLIST.md|IMPLEMENTED|
|2|Schema, reproducible 25+ orders, accounts, shipments, past refunds, three hostile notes|app/db.py, app/schema.sql|TESTED AND PASSED|
|2|Validated types, date, tier, condition, region, status, previous refund and exact cents|app/domain.py|TESTED AND PASSED|
|3|Ten sectioned, versioned documents, two conflicts, dated partial override and precedence|policies/, app/policy.py|TESTED AND PASSED|
|3|Search, inspectable inline evidence, unsupported questions and escalation|app/policy.py, app/agent.py|TESTED AND PASSED|
|3|Real server LLM, three typed tools, capped orchestration, memory, changes and isolation|app/agent.py, app/model.py|TESTED AND PASSED|
|4|Confirmation, recheck, idempotent execution, durable receipts, concurrency|app/operations.py, app/main.py|TESTED AND PASSED|
|5|503, cancellation then refund timeout, backoff, reconciliation, compensation and escalation|app/operations.py|TESTED AND PASSED|
|5|Authorization, prompt and note isolation, refusal, secret protection|app/main.py, app/agent.py|TESTED AND PASSED|
|6|15 checks, 3 per group, output, tool, citation, numeric and database assertions|evals/, reports/, README.md|TESTED AND PASSED|
|6|Two original failure accounts and exact changes by owner|README.md|BLOCKED|
|7|Brand, landing, responsive navigation, access, motion and accessibility|web/|TESTED AND PASSED|
|7|Overview, metrics, activity, pending queue, orders, refunds, search, detail and settings|web/|TESTED AND PASSED|
|7|Chat, presets, history, citations, approval, chaos, loading, errors, retries, results|web/|TESTED AND PASSED|
|7|Evaluation groups, details and failures, mobile and desktop browser tests|web/, tests/|TESTED AND PASSED|
|8|Hybrid search and relevance comparison|app/retrieval.py, reports/retrieval.json|TESTED AND PASSED|
|8|Grounding verification|app/grounding.py, tests/test_evidence.py|TESTED AND PASSED|
|8|Trace viewer with timing, scores and JSON|app/trace.py, web/Trace.tsx|TESTED AND PASSED|
|8|35 live cases|evals/extended.py|TESTED AND PASSED|
|8|Cost and latency, controlled end-to-end ablation|optional|NOT STARTED|
|9|Locked installs, secure env, DB initialization, API, architecture and persistent hosting|README.md, docs/, vercel.json, api/index.py|TESTED AND PASSED|
|9|Public GitHub source, unauthenticated live URL, deployed secrets, model, persistence and public smoke tests|Owner will upload and deploy manually|BLOCKED|
|10|Final evidence matrix and unresolved issues|ACCEPTANCE.md|IMPLEMENTED|
