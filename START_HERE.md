# Upload and submission

1. Extract the source archive. Upload the contents to the root of your GitHub repository. Confirm that `api/`, `app/`, `policies/`, `web/`, `package.json`, `vercel.json`, `.env.example` and `.gitignore` are visible. If the file picker skips dotfiles, use GitHub’s **Add file → Create new file** for those two files.
2. Follow [the Vercel instructions](docs/VERCEL.md). Test the production domain in a signed-out browser using [the acceptance checks](ACCEPTANCE.md).
3. Write the README post-mortem in your own words. The assignment asks for two observed failures and the exact change for each.
4. Submit both public links through the form from the assignment email using your KIIT account before noon IST on 31 December 2026.

## Debugging records

The [original run](reports/initial.json) passed 13 of 15. Look at each case’s input, expected output, actual intent and missing citation. Compare [the recorded patch](reports/context-fix.patch), [first passing baseline](reports/baseline.json) and [latest run](reports/latest.json).

| Case | Observed | Change in app/agent.py |
| --- | --- | --- |
| 5 | The second turn switched to PL-1009 but stayed in lookup. E1 was missing. | Clear previous intent and question when a new request names a replacement order. |
| 6 | The follow-up asked to cancel PL-1003. The router repeated the lookup and omitted C1. | Keep the active order, remove stale action context and suppress unrelated policy hits for the explicit follow-up. |

Seed dates are relative to the day a ledger is created. Use a new browser profile when checking the examples again.
