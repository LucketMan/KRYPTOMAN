АКТУАЛЬНОЕ ПРАВИЛО ДОКУМЕНТАЦИИ — 17.12.2026
Контролирующая спецификация — MASTER_TRADING_SPEC.md/.txt. Исторические статусные записи в сохранённом ниже тексте являются архивом и не описывают текущее состояние. Текущий код/тест/синхронизация подтверждаются только последним успешным workflow для точного HEAD.

# CURRENT VERIFIED BASELINE — 17 DECEMBER 2026

- Repository: `LucketMan/KRYPTOMAN`; branch: `feat/1m-impulse-forecast-entry`; PR #54 OPEN/DRAFT/UNMERGED; main unchanged.
- Last verified HEAD: `2a738d42c4ca9449f1a14de02f14b5563178f0ce`.
- Codespaces sync/full audit #50128058684: SUCCESS on exact HEAD; 66 tracked files, 0 missing, 0 different; 13 MD/TXT files inventoried; compileall PASS; pytest 298 passed, 10 skipped, 14 subtests; master MD/TXT audit PASS; `import main` PASS.
- Focused regression #50128070237: SUCCESS, 298 passed / 10 skipped / 14 subtests. Position Risk/Reversal #50128070296: SUCCESS, 271 tests / 10 skipped.
- Runtime files, temporary `1.txt`, artifacts, logs, SQLite/state, secrets and Runner files were preserved.
- Open release gates: out-of-sample predictive quality, controlled Telegram delivery, read-only Supabase/restart recovery, Order Book equivalence and 24/7 soak. Tests do not prove profitability or production readiness.
- Normative rules are only in `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt`; other docs describe implementation, operations or evidence and cannot introduce different trading rules. Historical snapshots are archival.
- One agent only: existing MAIN pipeline; `impulse_forecast.py` is an integrated helper, not a second scanner or bot. No automatic exchange execution, wallet access, automatic sizing/leverage or automatic position closing.

---


# KRYPTOMAN — NEWS performance notes

The NEWS module uses public, unauthenticated sources and deterministic processing. News is context, not a directional vote and never a standalone trade trigger.

The inherited diagnostic notes identified slow sequential community-source requests and repeated consent/redirect resolution as latency risks. The current module includes bounded request behavior, caching/circuit-breaker handling and background refresh integration in MAIN.

A live improvement claim must be based on a fresh KRYPTOMAN runtime report. Historical KRYPTONITE timings are not evidence of current KRYPTOMAN performance.
