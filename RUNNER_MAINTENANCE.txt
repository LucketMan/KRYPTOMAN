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
