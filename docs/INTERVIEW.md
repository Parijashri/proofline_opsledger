# Trace a decision during the interview

- Start from the three scenario definitions in web/workspace.tsx. Follow web/api.ts into app/main.py and inspect the desk cookie, request limits and the strict Turn model.
- In app/agent.py run, follow an ID-only reply after “I need a refund.” Explain the eight-turn context, explicit replacements, revision conflict and superseding of a pending request. Inspect the trace for the route actually used.
- In app/model.py compare the schema-constrained Gemini dialogue plan, the smaller local plan and app/offline.py. A model influences the interpretation of a request. It cannot directly write a receipt.
- Compare app/policy.py load, active and resolve with app/retrieval.py rank. Walk through R2, A1, E1 and D1. Explain why an exception changes only its own rule. Ranking and subject relevance are different checks.
- Use reports/answers.json and reports/retrieval.json to explain the difference between finding a section and returning the right sourced answer. Identify the vector-only miss. The rules answer benchmark does not establish a hosted model's accuracy.
- In app/domain.py eligibility_engine compute 9995 cents minus a 1000-cent fee, demonstrate the inclusive boundary, then apply the Enterprise or verified-defect waiver. R3 prohibits another credit even after a prior partial settlement.
- Follow app/operations.py from propose to _settle. Compare key, amount, order, action, snapshot, expiration and desk. Inspect the two transactions and the active_write index. Explain why an explicit session approval is not staff identity.
- For PL-1003 show the committed cancellation, settlement, lost response and receipt lookup. Distinguish unknown settlement from confirmed decline. Explain why a failed restoration requires escalation.
- Show where the customer note reaches Python and where it is excluded from inference and trace. A reviewed manifest helps prevent accidental corpus changes. A malicious maintainer could also edit the manifest.
- Demonstrate tests/test_acceptance.py and evals/run.py. Change a visible sentence or amount in an isolated test and confirm a failure. Compare ledger snapshots before and after.
- For a live extension change a reviewed policy, its rule logic, expected scope, boundary fixtures and evaluation case together. Regenerate the manifest only after review using docs/STABILIZATION.md. Rebuild the viewer and test pending approval invalidation.
- Describe commercial gaps including staff authorization, payment-provider reconciliation, monitoring, retention, model availability and larger, independently collected evaluation sets.
