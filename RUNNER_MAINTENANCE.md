# CURRENT VERIFIED BASELINE — 17 DECEMBER 2026

- Repository: `LucketMan/KRYPTOMAN`; active branch: `feat/1m-impulse-forecast-entry`.
- Verified baseline before this documentation-only refresh: `32dbd77b1cd5ce419c05f0163e8376e236fa743c`.
- Codespaces sync/audit run `50115691571`: SUCCESS; live Codespaces branch and HEAD matched this commit exactly.
- Codespaces audit: 66 tracked files, missing 0, different 0; 13 tracked MD/TXT documents inventoried. Existing untracked runtime files, `1.txt`, `artifacts/`, logs, SQLite/state files, Runner files and secrets were preserved.
- Live Codespaces checks: Python 3.14.2; compileall PASS; pytest 308 passed, 10 skipped, 14 subtests passed; master MD/TXT section/anchor audit PASS; `import main` PASS; tracked worktree clean.
- GitHub Actions on this baseline: focused regression run ID `50115702131` SUCCESS; position-risk regression run ID `50115702024` SUCCESS.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. PR #54 is OPEN, DRAFT and UNMERGED.
- Remaining release gates: out-of-sample predictive-quality evaluation, controlled Telegram delivery, fresh read-only Supabase verification, Order Book legacy-score equivalence review and sustained 24/7 soak. Passing tests and synchronization do not prove profitability or production readiness.
- No automatic exchange orders, wallet access, automatic sizing/leverage, or automatic position closing.
- Normative rule: `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt` are the sole controlling trading specification. Other documents may describe implementation, operations, tests or historical evidence, but must not add, weaken or contradict trading requirements. Older dated status snapshots below are historical and superseded.
- This is the verified baseline immediately before this documentation-only refresh. The new documentation commit must be re-synchronized and re-audited before its own HEAD is called verified.

---


# CURRENT REPOSITORY / CODESPACES STATUS — 17 DECEMBER 2026

> This is the authoritative status snapshot for this branch. Older dated status notes below are historical records and are superseded where they conflict with this snapshot.

- Repository: `LucketMan/KRYPTOMAN`; branch: `feat/1m-impulse-forecast-entry`; current HEAD: `3cdfb4c25c29b1507807fb55837b621200475ed5`.
- Codespaces self-hosted sync/audit run #233 (`50115136516`) completed SUCCESS on this exact HEAD. Its steps passed: exact feature checkout, safe fast-forward of `/workspaces/KRYPTOMAN`, Python compilation, tracked-file hash/inventory audit, full regression plus master MD/TXT audit, safe cache/runner maintenance, and final exact-HEAD/artifact-preservation verification.
- Codespaces audit compared 66 tracked files; the workflow's hash/inventory step completed successfully. Existing user artifacts and runtime data are preserved; no project files were deleted as part of this status update.
- GitHub Actions focused regression run #272 (`50115147899`) and Position Risk and Reversal run #331 (`50115147712`) both completed SUCCESS on this exact HEAD.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. PR #54 remains OPEN, DRAFT and UNMERGED.
- Release gates still open: historical/out-of-sample predictive performance, controlled live Telegram delivery, fresh read-only Supabase connectivity, legacy Order Book score-equivalence review, and sustained 24/7 soak. Green CI and source synchronization do not establish profitability or production readiness.
- No exchange order execution, wallet access, automatic position sizing, leverage selection, or automatic position closing is permitted.

---

# KRYPTOMAN Runner Storage Maintenance

## Purpose
Prevent persistent GitHub Actions self-hosted Runner storage from filling with obsolete checkouts, generated Python caches, old diagnostic logs, and accumulated workflow artifacts.

This is disk/workspace maintenance. It does not clear or reset the bot's analytical memory in `memory.py`, Supabase records, or any trading state.

## Automatic schedule
- The self-hosted runner maintenance job runs daily and is also called after self-hosted apply, finalize, verify, market-validation, and audit jobs.
- Regenerable project caches (`__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, and `.pyc`) are removed after jobs.
- Inactive runner workspace checkouts are eligible for removal only after 24 hours without file activity.
- Runner diagnostic `.log` files older than 14 days are removed.
- The 50 MiB threshold is a warning threshold for stale disposable workspace residue, not a limit on the active project or the Runner's required tool cache.

## GitHub Actions artifacts
- KRYPTOMAN source snapshots and market-validation reports are retained for no more than 7 days.
- The hosted artifact-cleanup workflow runs weekly, deletes expired KRYPTOMAN diagnostic artifacts, and keeps at most the two newest artifacts per KRYPTOMAN artifact family.
- Other repository artifacts and workflow run logs are not deleted by this policy.

## Protected data
The maintenance script must preserve:
- Active `/workspaces/KRYPTOMAN` source and its `.git` metadata.
- `.env`, secrets, credentials, and Runner registration/configuration.
- Supabase and other database data.
- Project `logs/`, `artifacts/`, and persistent data directories.
- Python virtual environments, Runner installation, Runner `_tool` cache, and active job workspace/temp paths.

No broad `rm -rf` against the project, Runner root, `_work`, or `_tool` is permitted. The maintenance script is conservative: if a path cannot be verified as disposable and inside the expected boundary, it skips it.

## Verification
Every maintenance run prints the number of bytes removed and the cleanup categories. The workflow logs should be checked after the first run to confirm the actual `RUNNER_WORKSPACE` path and the 50 MiB warning behavior. Never interpret a successful cleanup run as proof that the bot's trading logic is correct.
