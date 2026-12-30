# How a ticket becomes a ledger entry

## Components

The React application has two pages. FastAPI serves the Vite build locally. On Vercel, the CDN serves the frontend and a single Python function hosts the API. Each browser receives a random HttpOnly cookie. The database stores its digest as a partition key. Every order, conversation, proposal and receipt belongs to a partition. This is a public demonstration with synthetic orders. Real customer use would require authenticated staff accounts, roles and a payment integration.

## Decision flow

1. The API validates the turn and resolves the active ticket. A revision counter rejects racing replies. The previous question, intent and active order are scoped to the ticket. An explicit replacement order takes priority. An isolated order ID completes a pending request.
2. The retriever parses the Markdown documents into dated sections. It scores matched terms by inverse document frequency, gives extra weight to section headings and retrieves up to five candidates. Cross-references bring in controlling exceptions and base rules. Policy dates use UTC.
3. A server-side model selects a structured plan. The hosted transport uses a strict function call and local llama.cpp uses constrained JSON. Gemini uses a JSON schema with a route, evidence, mode, historical reference, search query, source sentence and optional draft. The other providers use a route and section ID. The system message is separate from user input. The prompt contains no database notes, amounts from order records, secrets or approval keys. A malformed provider plan or unavailable provider leads to a local review flag. A turn permits one plan, at most two reads per order for up to two orders and one optional wording check.
4. The answer renderer quotes policy sections verbatim and attaches inspectable evidence to rule-engine output. Gemini can rephrase policy, clarify intent and introduce an explanation. A numeric filter and a second model check screen drafts. Monetary amounts always come from the engine. The optional check receives only the draft and relevant verified statements. Missing support produces a human-review flag stored on the message and in the activity feed. Overview lists these review flags with links back to the ticket. No outside helpdesk is contacted.
5. Every new turn supersedes that ticket's pending proposal. A new eligible decision creates a proposal bound to the account, order, current facts, rules, evidence, amount, action, simulation mode and a random key. A separate user click confirms or declines it. Chat content cannot invoke the write operation.

## Three business tools

| Function | Trusted input and output |
|---|---|
| app/domain.py · order_lookup | Validated PL identifier and server-bound session → joined order, customer, shipment and prior receipt or missing |
| app/domain.py · eligibility_engine | Typed order with account, shipment, condition and refund history, active policy identifiers and action → decision in integer cents, reason and evidence |
| app/operations.py · refund_executor | Matching proposal key, order, amount, action, boolean human choice and authenticated demonstration session → durable outcome and events |

The model selects a read sequence. The server constructs the inputs from the database. It cannot accept an amount, tier or decision from the model. Policy precedence is documented in Refund Policy §4. A risk hold or prior refund blocks credit. Before dispatch, cancellation returns the full payment. Delivered items require an acceptable inspection and the applicable regional window. Late-return fees are rounded half up in cents. The tier and dated defect waivers change the fee only.

## Concurrency and recovery

SQLite uses WAL and BEGIN IMMEDIATE for writes. PostgreSQL uses row locks and a partial unique index for active settlement. Both have a unique order per ledger in refunds, a globally unique receipt key and a trigger checking approval on non-imported refunds. SQL parameters are bound. No public API permits importing records.

- Approval verifies the exact request and checks the order again. Changed proposals expire. Pending approvals also expire at execution after 30 minutes. Approval and any shipment change commit together.
- Settlement runs in a second transaction. The engine verifies the authorized facts just before posting, accounting for the cancellation already performed by this operation. Concurrent duplicate callers can observe a durable in-progress state. Replaying the key after completion returns the receipt state. A different proposal cannot create another refund on the same order.
- With Chaos Mode on, PL-1002 produces two simulated HTTP 503s before a successful read. The only automatically retried operation is the lookup. Backoff is 100 ms then 200 ms. Exhaustion flags the ticket for review.
- PL-1003 simulates an acknowledgement lost after settlement commits. The executor records the timeout and checks the receipt by its original key, order, ledger and amount. A positive match reconciles the operation. Confirmed rejection restores an unsent shipment. Uncertain outcomes remain blocked for human investigation. Startup and subsequent state reads reconcile orphaned operations after a grace period.
- This is a database-only payment simulator. A real processor would need its own idempotency and reconciliation API. The in-process request throttle limits bursts within each worker. Use platform limits and a provider budget on a public deployment.

## Data and reproducibility

The schema is installed on first use. app/db.py contains the fixtures. The demonstration uses 30 customers and orders with a single shipment per order and zero or one prior refund. PL-1004 through PL-1006 contain the only adversarial notes. New ledgers use UTC-relative dates. Existing records survive restarts. SQLite requires a writable durable directory. Vercel refuses to run without a Postgres URL. The required and extended local suites always use temporary SQLite. The optional dialogue --production command creates demo sessions on the public alias.

## Evidence controls and trace

The search implementation in app/retrieval.py builds two ranked lists. The word index in app/policy.py weights uncommon terms and section headings. A separate character trigram TF-IDF index creates one sparse vector per active section and scores each query with cosine similarity. Vector candidates need similarity of 0.14 or higher. When there is no word hit, at least one vector must reach 0.22. Weighted reciprocal rank fusion adds 1.5/(10 + word rank) and 1/(10 + vector rank), omitting missing ranks. The top five sections go first. Gemini also gets the remaining active sections to handle indirect phrasing. An order-specific decision instead loads the sections applied by code.

Before saving an answer or creating a proposal, app/grounding.py checks citation identity, version, text and applicability. For a policy answer the selected section must belong to the search results. The only allowed policy text is the matching quote plus applicable cross-references. For financial answers the checker independently reloads the order, reruns the rule engine, compares the decision and the rendered amount, checks the restocking charge against the net payment and confirms the cited percentage and window occur in the evidence. A mismatch removes the proposed credit and flags human review. This protects the output contract. It does not prove that a correctly quoted document is the best answer to every question.

Open **Execution trace** under an answer in Support Agent. The ticket stores the retrieval scores and evidence, sanitized model choice, read tool inputs and outputs, backoff attempts and verification result. After a human decision, the API joins the recorded executor events and outcome. Durations use a monotonic clock. Lookup duration includes backoff. The executor duration excludes user review time. Raw system instructions, credentials, approval keys and untrusted customer notes do not enter the trace. The application stores the review key separately for the authenticated browser to submit.

## Presentation security

Normal deployments reject framing and use a strict SameSite cookie. The private embedded development preview permits framing only with EMBEDDED_PREVIEW=1 outside Vercel. The preview uses a partitioned secure cookie in its browser context. The Chaos Mode preference lives in React state so the client does not require storage access inside an iframe. A reload returns Chaos Mode to off.

## Review and recovery details

The default no-credential path uses app/offline.py for constrained English routing. RULES_ONLY=1 selects it explicitly. A configured provider failure creates a review entry and retires pending proposals on that ticket. The service never silently switches a failed model request into a transaction. The policy corpus and approval executor are shared across planners.

PostgreSQL serializes approvals using FOR NO KEY UPDATE on the order. This remains compatible with the foreign key lock taken by a receipt insert. Settlement and recovery lock the operation row before changing its state. SQLite serializes writers via BEGIN IMMEDIATE. The server checks the 30-minute proposal lifetime on approval and state refresh. A replay can return an intermediate or terminal state but cannot reauthorize the key. For an uncertain response, refresh the original operation. Recovery checks run on startup and state reads, with a 120-second grace period on warm instances. No independent reconciliation worker runs.

A ticket latency sample sums the server-side chat turn durations. It excludes browser latency, user deliberation and the separate approval call. Provider usage requires provider-reported counts. If all calls have input and total counts and both blended USD rates are configured, the report estimates spend from input plus non-input tokens. Missing observations remain null. Cached tokens, reasoning charges and discounts can cause billing differences.
