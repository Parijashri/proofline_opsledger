# Publish on Vercel

## Before uploading

1. Unzip the source package. In the extracted folder, check that README.md, package.json, pyproject.toml, vercel.json, api, web and app are siblings.
2. Complete the two post-mortem entries in README.md in your own words. Open cases 5 and 6 in reports/initial.json and compare them with reports/latest.json. The exact original changes are in reports/context-fix.patch.
3. Create a **public** GitHub repository. Upload the **contents** of the folder, including subfolders, directly into the repository root. Do not upload the ZIP as one file. Check that .env.example and .gitignore are present. Some file pickers hide dotfiles. GitHub Desktop preserves these files. Keep .env and credentials out of GitHub.

## Connect the database

Create a Neon Postgres project using the [Neon console](https://console.neon.tech). In **Connect**, select a pooled connection and copy the full connection string with TLS enabled. Treat it as a password. Use an empty database for OpsLedger. Vercel's Neon integration also works if it creates DATABASE_URL in the project.

## Import and deploy

1. Open [Vercel New Project](https://vercel.com/new) and import the GitHub repository. Choose **Vite** as the framework preset with the repository root as the project root. The checked-in configuration runs npm ci and npm run build. It serves dist and routes API requests to the Python function.
2. Add **DATABASE_URL** as a sensitive production environment variable. Paste the Postgres connection string only into Vercel.
3. Choose one model setup. The simplest explicit secret is **AI_GATEWAY_API_KEY** from your Vercel team's [AI Gateway](https://vercel.com/docs/ai-gateway/authentication-and-byok/api-keys). Alternatively set **LLM_API_KEY** to your own OpenAI API key. If neither is set, the deployed function uses Vercel's rotating [OIDC identity](https://vercel.com/docs/ai-gateway/authentication-and-byok/oidc) for AI Gateway when available. Check account access and credits before the demonstration. The two hosted routes select GPT-4.1 mini. Configure spending limits on the provider account. Do not set both keys or add a VITE_ prefix. Never upload the local Qwen .env.
4. Select **Deploy**. If you change secrets later, redeploy. Make the **production domain** accessible without a Vercel sign-in. Use the production URL, avoiding protected preview links.

## Verify before submitting

- Use a private window signed out of GitHub and Vercel. Check both links. On the live site, open /api/health. Expect database ready and model_configured true. Only a successful ticket proves the credential has access.
- Enter the workspace. Settings should show PostgreSQL. In Support Agent run all three presets. Open an inline citation, decline the injection case, and approve the chaos case. Check PL-1003 in Orders and exactly one matching row in Refunds. Refresh in the same window. Recheck after redeployment with the same cookie and database.
- Turn on Chaos Mode and ask for a refund on PL-1002. Verify both retry delays. Try a missing ID and a follow-up. Test one question with no policy answer.
- A provider error means the application did not receive a usable model plan. Check model credentials, provider credits and Vercel logs. If workspace initialization fails, check DATABASE_URL, TLS, database access and the deployment's Python build log.
- Submit the public repository URL and production URL through the assignment form using the required university account. The local preview is for design review only.
