АКТУАЛЬНОЕ ПРАВИЛО ДОКУМЕНТАЦИИ — 17.12.2026
Контролирующая спецификация — MASTER_TRADING_SPEC.md/.txt. Исторические статусные записи в сохранённом ниже тексте являются архивом и не описывают текущее состояние. Текущий код/тест/синхронизация подтверждаются только последним успешным workflow для точного HEAD.

# CURRENT VERIFIED BASELINE — 17 DECEMBER 2026

- Repository: `LucketMan/KRYPTOMAN`; PR head branch: `feat/1m-impulse-forecast-entry`; policy branch alias: `feat/scalping-timeframe-policy`; PR #54 is OPEN, DRAFT and UNMERGED.
- Last verified parent HEAD before this documentation-status refresh: `25268599c124fae9064f2f9cf6c85032516daff9`.
- Codespaces sync/audit run `50125956621`: SUCCESS; live Codespaces branch and HEAD matched this exact parent commit.
- Codespaces audit: 66 tracked files, missing 0, different 0; 13 tracked MD/TXT files inventoried. Existing untracked runtime files, temporary operator log, artifacts, logs, SQLite/state files, Runner files and secrets were preserved.
- Live Codespaces checks on that parent: Python 3.14.2; compileall PASS; pytest 298 passed, 10 skipped, 14 subtests passed; master MD/TXT section/anchor audit PASS; `import main` PASS.
- GitHub Actions on that parent: focused regression run `50125975789` SUCCESS; Position Risk and Reversal run `50125975867` SUCCESS.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. No merge to main has occurred.
- Remaining release gates: out-of-sample predictive-quality evaluation, controlled live Telegram delivery, fresh read-only Supabase/restart verification, Order Book legacy-score equivalence review and sustained 24/7 soak. Passing tests and synchronization do not prove profitability or production readiness.
- No automatic exchange orders, wallet access, automatic sizing/leverage, or automatic position closing.
- Normative rule: `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt` are the sole controlling trading specification. Other documents may describe implementation, operations, tests or historical evidence, but must not add, weaken or contradict trading requirements. Older dated status snapshots below are historical and superseded.
- This documentation-status refresh changes no trading logic. Its new HEAD must pass its own exact-HEAD regression and Codespaces audit before being called verified.

---


# KRYPTOMAN implementation and verification

## Target
Maintain a separate KRYPTOMAN deployment: repository `LucketMan/KRYPTOMAN`, Telegram bot `@KRYPTOMAN_AI_bot`, and its own Supabase project. The legacy KRYPTONITE agent/repository remains untouched.

## Controlling trading logic
Use the 17 December 2026 MASTER TRADING LOGIC & SYSTEM REQUIREMENTS in `MASTER_TRADING_SPEC.md` and its aligned plain-text copy. The final decision gate is fail-closed: a mandatory signal-quality rejection also rejects the nested profitability scenario. The required scalp MTF gate is directional agreement between closed 5m and 15m candles, a valid 30m structural snapshot (neutral is allowed; confirmed opposite BOS/CHoCH/MSS blocks), and 4/5 technical families aligned on both primary frames. A countertrend 1h is a risk condition, not an automatic veto; it requires all 5/5 families on both 5m and 15m plus the remaining structural and risk gates. 2h/4h are context only and never require directional support or automatically veto. 1m runs the separate IMPULSE FORECAST → PREPARED ENTRY ZONE → PULLBACK CONFIRMATION lifecycle and never votes in the five-family direction consensus; 1d remains context-only. Entry/SL/TP geometry is structural; fees, slippage and funding are included; TP2 Net R/R >=1.50. Profit protection activates after about +2% favorable price movement and is advisory only.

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
