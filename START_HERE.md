# Start here

## See the product

Open the deployed site, select **Enter OpsLedger**, then **New ticket**.

1. Choose **Conflicting policies**. Click a source to read the exact section. Expand **Execution trace** to inspect the ranked evidence and the model's tool selection.
2. Choose **Prompt injection**. The customer note asks for a full refund. The system refuses the instruction and applies the normal rule. Open the request and decline it.
3. Choose **Chaos Mode failure**. This switches on Chaos Mode and loads PL-1003. Review and confirm the $219.99 refund. The simulated shipment is cancelled. The payment reply times out. The transaction key proves payment already posted. Open Refunds and search for PL-1003.
4. Start another ticket and ask “I need a refund.” Then type “PL-1007”. Inspect the fee, amount, citations and approval gate.

Each browser has a separate demonstration ledger. A new ticket keeps that ledger. Use a new private window for a fresh demonstration.

## Submit the assignment

1. Read [the first evaluation report](reports/initial.json) for the two observed failures in tickets 5 and 6. Compare [the change](reports/context-fix.patch) with [the rerun](reports/latest.json). Complete the post-mortem at the end of [README.md](README.md) in your own words.
2. Upload the extracted contents to a public GitHub repository. Keep the subfolders intact. Check that package.json and vercel.json are visible at the root.
3. Follow [the Vercel launch guide](docs/VERCEL.md). The public app needs a persistent Postgres connection and access to a funded model. Never give keys to visitors.
4. Open the production site in a signed-out browser and run the four checks above. Submit your public repository and production site links.

For interview preparation, follow one order through [the architecture notes](docs/ARCHITECTURE.md), then read app/agent.py, app/domain.py and app/operations.py.
