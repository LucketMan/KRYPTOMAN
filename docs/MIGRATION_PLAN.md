# CURRENT REPOSITORY / CODESPACES STATUS — 17 DECEMBER 2026

> This is the authoritative status snapshot for this branch. Older dated status notes below are historical records and are superseded where they conflict with this snapshot.

- Verified source HEAD before this documentation refresh: `3cdfb4c25c29b1507807fb55837b621200475ed5` on `feat/1m-impulse-forecast-entry`.
- Codespaces self-hosted sync/audit run #233 (`50115136516`) completed SUCCESS on that exact HEAD. Safe fast-forward, Python compilation, tracked-file hash/inventory audit (66 tracked files), full regression plus master MD/TXT audit, safe cache maintenance and final exact-HEAD/artifact-preservation verification passed.
- GitHub Actions focused regression #272 (`50115147899`) and Position Risk and Reversal #331 (`50115147712`) completed SUCCESS on the same source HEAD.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`; PR #54 remains OPEN, DRAFT and UNMERGED.
- Remaining release gates: historical/out-of-sample predictive performance, controlled live Telegram delivery, fresh read-only Supabase connectivity, legacy Order Book score-equivalence review and sustained 24/7 soak. CI does not prove profitability or production readiness.
- Automatic exchange execution, wallet access, position sizing, leverage selection and automatic position closing remain prohibited.

---

# KRYPTOMAN implementation and verification

## Target
Maintain a separate KRYPTOMAN deployment: repository `LucketMan/KRYPTOMAN`, Telegram bot `@KRYPTOMAN_AI_bot`, and its own Supabase project. The legacy KRYPTONITE agent/repository remains untouched.

## Controlling trading logic
Use the 17 December 2026 MASTER TRADING LOGIC & SYSTEM REQUIREMENTS in `MASTER_TRADING_SPEC.md` and its aligned plain-text copy. The final decision gate is fail-closed: a mandatory signal-quality rejection also rejects the nested profitability scenario. The required MTF gate is 5m+15m+30m agreement, 1h-or-4h support, 4/5 technical families with two intraday frames per family, two consecutive closed 5m confirmations and opposing-CHoCH vetoes. 1m runs the separate IMPULSE FORECAST → PREPARED ENTRY ZONE → PULLBACK CONFIRMATION lifecycle and never votes in the five-family direction consensus; 1d remains context-only. Entry/SL/TP geometry is structural; fees, slippage and funding are included; TP2 Net R/R >=1.50. Profit protection activates after about +2% favorable price movement and is advisory only.

## Integrated components
Python-only deterministic runtime: public Bybit USDT linear perpetual market data, validation, five-family decisions, structural risk, position monitoring, emergency monitoring, Telegram, local-first memory, news, Order Book and optional blockchain/whale context.

## External configuration
- Telegram: `KRYPTOMAN_TELEGRAM_BOT_TOKEN`, `KRYPTOMAN_TELEGRAM_CHAT_ID`, optional `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS`.
- Supabase: `KRYPTOMAN_SUPABASE_DB_URL`.
- Secrets must remain in Codespaces/GitHub secret storage; never commit them or send them in chat.
- Apply `supabase/migrations/0001_kryptoman_memory.sql` to the dedicated KRYPTOMAN database before remote memory sync.

## Position and Order Book rules
- Multiple simultaneous positions on different symbols are allowed; only one user-confirmed OPEN position per symbol is allowed. A confirmed open symbol is excluded from new LONG/SHORT entry scanning until confirmed closure, while its position monitor continues.
- Telegram signal flow is watch signal -> user confirms actual fill -> position monitoring. Stopping monitoring does not close the exchange position.
- Order Book collector runs as optional context for the dynamically selected universe. Fresh synchronized depth imbalance may feed bounded RISK context only; it is not a technical family or directional vote. Exact legacy-score equivalence remains pending review of the user's reference implementation.
- No private exchange account access, position sizing, leverage recommendation or order execution.

## Verification gates
1. Python compilation and complete offline test suite.
2. Component self-tests for memory, Telegram, news, risk, microstructure and Order Book.
3. Strict MTF/CHoCH/temporal confirmation and scenario-geometry regression tests.
4. One-open-position-per-symbol enforcement, same-symbol signal suppression, persistence across restart, and per-position monitoring tests.
5. Supabase connectivity and schema verification against the dedicated project.
6. Telegram token/chat identity verification and a startup delivery receipt to the private owner chat.
7. Historical/backtest signal-quality evaluation and 24/7 soak test.

Updates merged to `main` trigger the guarded Codespaces apply workflow. It synchronizes tracked project files in place to `/workspaces/KRYPTOMAN`, does not create full-project backup copies, and preserves `.git`, Runner credentials/internals, local databases, ignored environment files, runtime logs and private user data. It compiles and tests the source but does not start MAIN. Verify the apply/finalize runs and their results. If synchronization fails, preserve local Runner state and runtime data; never use a blind hard reset.

## Current verification reference

The latest verified Codespaces inventory, source-hash comparison, offline test results and outstanding release gates are recorded in [KRYPTOMAN_AUDIT.md](../KRYPTOMAN_AUDIT.md). The controlling trading rules remain in [MASTER_TRADING_SPEC.md](../MASTER_TRADING_SPEC.md) and its aligned TXT counterpart.


## 1m forecast lifecycle — 17 December 2026

The authoritative lifecycle and mirrored LONG/SHORT scenarios are specified in both master trading specification files. The helper is integrated into MAIN, not a second scanner. It prepares the opposite entry zone before target touch, monitors fresh Last Price and requires a later closed 1m candle to confirm the pullback. Existing senior MTF, five-family 4/5, risk, structural SL/TP and Net RR gates remain in force. User execution remains manual. Implementation remains isolated on draft PR #54. On current HEAD bb33db18, focused regression #267 passed 308 tests (10 skipped, 14 subtests), and Position Risk and Reversal #326 passed 272 tests (10 skipped). Live Codespaces parity is not yet verified on bb33db18: sync run #228 is queued; last confirmed live-root parity was on 93d236cb. Historical/out-of-sample quality, live Telegram, Supabase read-only, Order Book equivalence and 24/7 soak remain release gates.
