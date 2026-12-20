# KRYPTOMAN — CODESPACES / RUNNER MAINTENANCE
Date: 20.12.2026

## Source authority
GitHub main is the verified source. Before launch, check exact HEAD SHA and compare the Codespaces working tree. Do not overwrite or delete secrets, Supabase/runtime databases, user state, logs, artifacts or unrelated untracked files during sync.

## Safe maintenance
- Remove only regenerable Python/test caches and stale completed job workspaces under documented age/size rules.
- Preserve active workspaces, runner installation, tool cache, .git, virtual environments, secrets, persistent runtime state, project logs and data.
- Never stop an active bot or process automatically without explicit user authorization.
- Record removed bytes, preserved paths, source SHA, live SHA and worktree status.

## Verification
Compile Python, validate MD/TXT and JSON/JSONL, run regression suites, compare source hashes, and report exact status. A successful runner maintenance or source sync is not proof of trading readiness.

## Trading policy
Main working frames are 1h → 30m → 15m → 5m. 4h/2h are optional context only and cannot gate a qualified signal. 1m/2m are completely excluded from decision, Entry Zone, risk, Telegram and lifecycle. No minute confirmation or wait.
