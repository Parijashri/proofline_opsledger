# Candidate working notes

Evidence only. The candidate should check these records, supply their own explanation and write the final README section. No personal experience is inferred.

The [initial report](../reports/initial.json) records 13/15. The two failures below are the only false passed flags. Compare the [recorded change](../reports/context-fix.patch), [subsequent baseline](../reports/baseline.json) and [current rerun](../reports/latest.json) at cases 5 and 6. The patch documents changes to planner inputs. It cannot establish the model’s internal reasoning.

## Case 5 · Switching orders

- **Reproduction.** Send “Look up PL-1001”, then “Actually refund PL-1009 instead.” in the same chat.
- **Observed failure.** The second response selected PL-1009 correctly but retained order_lookup. No decision followed. The check failed with “Missing citation E1, got []”.
- **Cause supported by the patch.** An explicit replacement carried the previous question and lookup intent into routing. The identity changed while the action stayed stale.
- **Recorded change.** In app/agent.py, before inference, apply `if ids and not ID.fullmatch(text): context = {}`. An isolated ID can still complete an unfinished request.
- **Verification.** Both subsequent reports show refund, lookup and eligibility, E1 and R2, with 4,860 cents for PL-1009. The EU window permits day 41. The fee is 540 cents on 5,400 paid.
- **Candidate to add.** [How did you distinguish an order-selection failure from a routing failure? What alternative did you consider?]

## Case 6 · Changing the action on the same shipment

- **Reproduction.** Send “Check the shipping status for PL-1003”, then “Cancel that shipment and refund it.”
- **Observed failure.** The second turn remained order_lookup for PL-1003, with no eligibility decision. The check failed with “Missing citation C1, got []”.
- **Cause supported by the patch.** The follow-up needed the existing order ID. The planner also received the previous lookup intent and retrieval context.
- **Recorded change.** For an explicit action without a new ID, app/agent.py narrows context to `{"active_order": oid}`. For references such as “that” or “it”, it clears stale policy hits before routing. The separate Gemini memory path was added later.
- **Verification.** Both subsequent reports show cancel, lookup and eligibility, C1 and 21,999 cents. Case 6 checks the proposal only. Case 8 separately checks approved cancellation and reconciliation.
- **Candidate to add.** [What made this follow-up different from case 5? What would you monitor for future regressions?]

[Candidate to write and approve both final accounts in README.md.]
