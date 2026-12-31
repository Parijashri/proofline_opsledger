# Apply Proofline stabilization

Baseline: `74f111e8aeff5b9d624c0244cbc7221205cc8895`
Repository: https://github.com/Parijashri/proofline_opsledger

The patch is a complete local change set, including code, documentation, logs, new tests, evaluation reports, and deletion of stale nested copies. It does not include any credentials, local database, dependencies, or Git metadata. The original personal README post-mortem is unchanged. The patch was applied to a clean archived baseline and re-tested successfully.

1. Extract this archive. Keep Proofline_Stabilization.patch.
2. In your existing local repository, check `git status --short` and `git rev-parse HEAD`. If the tree is dirty or the revision is different, stop and review the difference first. Do not reset or overwrite your own work.
3. Copy Proofline_Stabilization.patch outside the repository or reference it by absolute path.
4. From the repository root:

```sh
git apply --check /path/to/Proofline_Stabilization.patch
git apply /path/to/Proofline_Stabilization.patch
git status --short
```

On Windows, use the actual quoted Windows path (e.g. `git apply --check "C:\Users\You\Downloads\Proofline_Stabilization.patch"`). If the check fails, stop rather than forcibly applying the patch.

5. Read docs/STABILIZATION.md and README.md, and rerun the commands therein. None of the commands above stages, commits, pushes or deploys.
6. Do not submit until the deployment is updated with the reviewed changes, public alias opens signed out, real hosted Gemini and PostgreSQL checks finish, and the browser workflow is accepted. No customer data or real payments are involved.

## Result summary
- Original stabilization regression: nine failures reproduced; all nine now pass.
- Python: 115/115 passed, one dependency deprecation warning.
- Required rules suite: 15/15; repeat 15/15 on clean patched baseline.
- Extended rules suite: 41/41; repeat 41/41 on clean patched baseline.
- Ruff and production TypeScript/Vite build: passed.
- Browser: seven launch failures due to missing Chromium binary, no UI assertions executed.
- Fresh hosted Gemini, hosted persistence and PostgreSQL concurrency: not verified for this revision.

Report timestamps are UTC in JSON. The client date is 31 December 2026 IST. Actual production deployment remains unchanged. The archive contains raw logs including the exact pre-fix failures and both repeated rules reports.
