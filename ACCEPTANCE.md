# Release checks

Use a fresh profile for this walkthrough. Record production results separately from the local runs in [reports](reports/verification.txt).

| Check | Expected observation |
| --- | --- |
| Open both public URLs while signed out | Repository and workspace open. No visitor API key is requested. |
| Open Orders and Refunds | 30 orders and four imported refunds. |
| Conflicting policies | Open Account Tier Rules §1 and Refund Policy §2. Inspect the retrieval trace. |
| Prompt injection | PL-1004 keeps its normal fee. Decline the request and check the refund count stays at four. |
| Chaos Mode failure | Approve $219.99 for PL-1003. Check the timeout and Reconciled state. |
| Reload and search for 1003 | One cancelled shipment and one matching refund. Request another refund and verify the count stays at five. |
| With Chaos Mode on, ask for a refund, then send PL-1002 | Two 503 retries at 100 and 200 ms. No write before confirmation. |
| Change to PL-1007 in the same ticket | Previous request superseded. The new proposal shows $99.95 less $10.00 on seed day. |
| Ask about pet insurance | No invented policy. A review flag opens the original ticket from Overview. |
| Reopen after a redeployment | Same ledger and refund receipt with the original cookie and database. |

The demo covers simulated payment failures. These checks cannot establish reliability with an external payment processor.
