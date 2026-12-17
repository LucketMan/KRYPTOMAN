АКТУАЛЬНОЕ ПРАВИЛО ДОКУМЕНТАЦИИ — 17.12.2026
Контролирующая спецификация — MASTER_TRADING_SPEC.md/.txt. Исторические статусные записи в сохранённом ниже тексте являются архивом и не описывают текущее состояние. Текущий код/тест/синхронизация подтверждаются только последним успешным workflow для точного HEAD.

# CURRENT VERIFIED BASELINE — 17 DECEMBER 2026

- Repository: `LucketMan/KRYPTOMAN`; branch: `feat/1m-impulse-forecast-entry`; PR #54 OPEN/DRAFT/UNMERGED; main unchanged.
- Last independently verified HEAD: `5c557614962814eb98433a35eeb2eefa0f004c47`.
- Codespaces sync/full audit #50127145526: SUCCESS on exact HEAD; 66 tracked files, 0 missing, 0 different; 13 MD/TXT files inventoried; compileall PASS; pytest 298 passed, 10 skipped, 14 subtests; master MD/TXT audit PASS; `import main` PASS.
- Focused regression #50127165564: SUCCESS, 298 passed / 10 skipped / 14 subtests. Position Risk/Reversal #50127165195: SUCCESS, 271 tests / 10 skipped.
- Runtime files, temporary `1.txt`, artifacts, logs, SQLite/state, secrets and Runner files were preserved.
- This documentation refresh must be synchronized and audited at its own exact HEAD. Open release gates: out-of-sample predictive quality, controlled Telegram delivery, read-only Supabase/restart recovery, Order Book equivalence and 24/7 soak.
- Normative rules are only in `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt`; other docs describe implementation, operations or evidence and cannot introduce different trading rules. Historical snapshots are archival.
- One agent only: existing MAIN pipeline; `impulse_forecast.py` is an integrated helper, not a second scanner or bot. No automatic exchange execution, wallet access, automatic sizing/leverage or automatic position closing.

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

# KRYPTOMAN — NEWS performance notes

The NEWS module uses public, unauthenticated sources and deterministic processing. News is context, not a directional vote and never a standalone trade trigger.

The inherited diagnostic notes identified slow sequential community-source requests and repeated consent/redirect resolution as latency risks. The current module includes bounded request behavior, caching/circuit-breaker handling and background refresh integration in MAIN.

A live improvement claim must be based on a fresh KRYPTOMAN runtime report. Historical KRYPTONITE timings are not evidence of current KRYPTOMAN performance.
