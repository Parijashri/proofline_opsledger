# Deploy OpsLedger on Vercel

## Connect the services

Use a dedicated PostgreSQL database for the demo. The connection role needs permission to create tables, indexes, functions and triggers. A pooled Neon connection with TLS works with the Psycopg adapter. Tables initialize on the first API request. Never use customer data.

In Vercel, import the GitHub repo with the Vite preset and the repository root as the project directory. The build uses npm ci, npm run build and dist. The Python API uses the pinned dependencies in pyproject.toml and uv.lock.

Set production environment variables under **Project → Settings → Environment Variables** before deploying.

| Name | Value |
| --- | --- |
| DATABASE_URL | Pooled PostgreSQL connection string from the database provider. The Vercel integration’s POSTGRES_URL is also recognized. |
| GEMINI_API_KEY | Google AI Studio server secret. Takes priority over the alternatives below. |
| GEMINI_MODEL | Optional model override. Defaults to gemini-3.1-flash-lite. |
| LLM_API_KEY | A funded OpenAI project key for the default GPT-4.1 mini model. |
| AI_GATEWAY_API_KEY | Alternative to LLM_API_KEY for Vercel AI Gateway. Choose one. |

The gateway also supports a Vercel OIDC token when the project has gateway access. Use an explicit provider key if unsure. Set a spending limit and configure platform rate limits for public access. The application throttle uses the shared database for session, chat and evaluation starts.

Never upload .env, local model weights or database credentials. Keep secrets out of VITE_ variables. Redeploy after changing settings.

## Check the production domain

1. Open /api/health. Expect database ready, policy_integrity true and model_configured true. If available, revision must match the intended Git commit. This checks configuration. Send a real ticket to verify provider access.
2. Visit /workspace while signed out. Settings should show PostgreSQL. Check that the demo opens without a visitor key.
3. Follow [the acceptance checks](../ACCEPTANCE.md). Keep the same browser profile for the persistence check.

## If the workspace fails

Open Vercel’s runtime logs for api/index.py. Match the request reference shown by the app. An HTTP 500 with no reference may indicate failure before FastAPI starts. Check function imports, Python dependencies and the bundled app SQL and policy files. For a missing DATABASE_URL message, verify the variable is assigned to Production and redeploy. For an initialization error, verify the connection, TLS and DDL permissions. For a chat-only 503, check provider access, model support and credits.

The public demo permits one ledger per browser session. A new private browser profile starts with fresh records. Clearing a cookie does not erase server-side records.

For a deterministic demo with no external inference, set RULES_ONLY=1 on the server. Health then reports model_configured false by design. Keep DATABASE_URL configured. After deploying, compare a known demo receipt in the same browser before and after another deployment on the same domain. Changing databases, hosts or cookies can make previous records invisible. Avoid testing with real payments.

## Release this change

Use the existing proofline_opsledger project and its linked production branch. Keep the current pooled DATABASE_URL and GEMINI_API_KEY, select GEMINI_MODEL=gemini-3.1-flash-lite and leave RULES_ONLY unset or 0. No VITE_ secret is needed. Keep optional price variables empty unless rates are known. Verify production access on the public alias, since the deployment-specific preview can require Vercel login.

The same initialization transaction creates evaluation_runs and a partial unique index. Grant DDL privileges in the dedicated demo database. The function bundle must include evals/*.py, app SQL, policies (including manifest.sha256) and the historical reports/latest.json. The configured function limit is 60 seconds. Dashboard requests process one ticket with reduced provider timeouts. A killed request times out in the reporting database on the next status check. Temporary files hold disposable ticket fixtures only.

After deployment, visit /workspace#evaluations, start a run, reload mid-run and verify that the same run finishes. Check the displayed model, case failures and receipt count. Run `uv run python -m evals.dialogue --production` against the existing alias. Use the same host and browser after another release to verify a previously created conversation, pending proposal within 30 minutes, settled receipt and evaluation ID. Protect production spending with provider quotas and Vercel rate limits.
