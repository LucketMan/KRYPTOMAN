> **CURRENT SOURCE AUDIT — 17 DECEMBER 2026**
> Repository `LucketMan/KRYPTOMAN`; branch `fix/scalping-rules-final-alignment`; PR #55 is open/draft and unmerged. Source baseline `7568d0c9fb730e3a2399eedafe1708917ad91c5b` has successful GitHub focused regression and position-risk/reversal workflows on that exact SHA. This documentation/workflow update is a new revision and requires its own CI plus self-hosted Codespace exact-HEAD sync, full test run, import and MD/TXT audit before declaring complete or advising bot launch. The Codespace hash for this revision is not yet verified. Live Telegram/Bybit replay, out-of-sample signal quality, Order Book equivalence, fresh read-only Supabase/restart validation and sustained 24/7 soak remain release gates. No profitability or production-readiness claim.
> **Controlling trading rules:** `MASTER_TRADING_SPEC.md` and `.txt`. Older dated branch/HEAD/test/status blocks in this document are historical and superseded by this current audit note and the master spec. Normative policy: 5m direction + two closed candles; valid 15m must agree; 30m neutral allowed, strong confirmed opposing structure blocks; 1h risk context only with enhanced countertrend checks; 2h/4h context without automatic veto; 1m forecast → prepared zone → zone touch → later closed-candle pullback → existing MTF/family/structure/risk gates. Missing/invalid data never confirms. Structural Entry/SL/TP; Net TP2 R/R >=1.50 after costs; 4/5 families on both 5m and 15m; manual execution only; no exchange trading API, automatic order/position control, sizing or leverage. Telegram only approved zone/confirmed/cancel statuses, no raw 1m or NO TRADE spam.

> **CURRENT POLICY AUDIT — 17 DECEMBER 2026**
> Repository `LucketMan/KRYPTOMAN`; branch `fix/scalping-rules-final-alignment`; PR #55 is unmerged. This policy audit aligns the current documentation with the user's scalping rules. The updated commit requires exact-HEAD CI and Codespaces verification; it is not yet certified live-synced, production-ready, or profitable.
> **Normative rules:** 5m sets short-term direction on closed candles; two consecutive closed 5m candles confirm. 15m must be valid and agree; neutral/missing/opposite blocks. 30m structural control: neutral allowed, strong confirmed opposing BOS/CHoCH/MSS requires wait/cancel. 1h risk context, not a directional veto; opposing 1h permits countertrend only with 4/5 families on each primary frame, enhanced 5m/15m structure, confirmed 1m impulse/pullback, clear space to opposing zone, and TP2 Net R/R >=1.50 after costs. 2h/4h context only, no automatic veto. 1m forecasts counter-impulse, prepares zone/invalidation, then waits for zone touch and a later closed-candle pullback; never votes direction or emits final signal alone. Invalid/missing data is never confirmation. No thresholds weakened.
> Structural Entry/SL/TP1/2/3; 0.30%/0.50%/1.00% are guides only when structure allows; no artificial TP. Telegram statuses only: PREPARED ENTRY ZONE, one-time ENTRY ZONE APPROACHING, LONG CONFIRMED, SHORT CONFIRMED, and CANCELLED for a previously sent zone. No NO TRADE, raw 1m alerts, developing reversals, weak/conflicting signals or duplicates. Manual execution only; no exchange orders, wallet access, automated sizing/leverage, or automatic closing. Older status blocks are historical, not current verification.

---

АКТУАЛЬНОЕ ПРАВИЛО ДОКУМЕНТАЦИИ — 17.12.2026


> **HISTORICAL REPOSITORY STATUS — SUPERSEDED BY AUDIT UPDATE — 17 DECEMBER 2026 (PR #55, NOT YET MERGED OR VERIFIED IN CODESPACES)**
> Current review branch: `fix/scalping-rules-final-alignment`; policy/code baseline `38531b6addd5ff4ac444c43d0de017c735605ae7`. It includes current `main` at `f516c9c62ead8dae5ba22257a661780a06594075` (0 commits behind). PR #55 is open/draft. This revision aligns the 1h countertrend policy with the master requirement: keep 4/5 families on each closed 5m and 15m frame, require strengthened structure/impulse-pullback/room/Net R/R checks, and do not add a 5/5 gate. No CI run is recorded for the exact policy SHA; Codespaces exact-HEAD sync, full regression, MD/TXT audit and import check remain unverified. Historical snapshots below are archival, not proof for this revision. Release gates remain open: historical/out-of-sample signal quality, controlled Telegram delivery, current read-only Supabase/restart check, Order Book equivalence review and sustained 24/7 soak. Do not claim production readiness or profitability.
Контролирующая спецификация — MASTER_TRADING_SPEC.md/.txt. Исторические статусные записи в сохранённом ниже тексте являются архивом и не описывают текущее состояние. Текущий код/тест/синхронизация подтверждаются только последним успешным workflow для точного HEAD.

# HISTORICAL VERIFIED BASELINE — NOT CURRENT HEAD — 17 DECEMBER 2026

- Repository: `LucketMan/KRYPTOMAN`; active branch: `feat/1m-impulse-forecast-entry`.
- Verified baseline before this documentation-only refresh: `32dbd77b1cd5ce419c05f0163e8376e236fa743c`.
- Codespaces sync/audit run `50115691571`: SUCCESS; live Codespaces branch and HEAD matched this commit exactly.
- Codespaces audit: 66 tracked files, missing 0, different 0; 13 tracked MD/TXT documents inventoried. Existing untracked runtime files, `temporary operator log`, `artifacts/`, logs, SQLite/state files, Runner files and secrets were preserved.
- Live Codespaces checks: Python 3.14.2; compileall PASS; pytest 308 passed, 10 skipped, 14 subtests passed; master MD/TXT section/anchor audit PASS; `import main` PASS; tracked worktree clean.
- GitHub Actions on this baseline: focused regression run ID `50115702131` SUCCESS; position-risk regression run ID `50115702024` SUCCESS.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. PR #55 is OPEN, DRAFT and UNMERGED.
- Remaining release gates: out-of-sample predictive-quality evaluation, controlled Telegram delivery, fresh read-only Supabase verification, Order Book legacy-score equivalence review and sustained 24/7 soak. Passing tests and synchronization do not prove profitability or production readiness.
- No automatic exchange orders, wallet access, automatic sizing/leverage, or automatic position closing.
- Normative rule: `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt` are the sole controlling trading specification. Other documents may describe implementation, operations, tests or historical evidence, but must not add, weaken or contradict trading requirements. Older dated status snapshots below are historical and superseded.
- This is the verified baseline immediately before this documentation-only refresh. The new documentation commit must be re-synchronized and re-audited before its own HEAD is called verified.

---


# KRYPTOMAN implementation and verification

## Target
Maintain a separate KRYPTOMAN deployment: repository `LucketMan/KRYPTOMAN`, Telegram bot `@KRYPTOMAN_AI_bot`, and its own Supabase project. The legacy KRYPTONITE agent/repository remains untouched.

## Controlling trading logic
Use the 17 December 2026 MASTER TRADING LOGIC & SYSTEM REQUIREMENTS in `MASTER_TRADING_SPEC.md` and its aligned plain-text copy. The final decision gate is fail-closed: a mandatory signal-quality rejection also rejects the nested profitability scenario. The required scalp MTF gate is directional agreement between closed 5m and 15m candles, a valid 30m structural snapshot (neutral is allowed; confirmed opposite BOS/CHoCH/MSS blocks), and 4/5 technical families aligned on both primary frames. A countertrend 1h is a risk condition, not an automatic veto; the 4/5 family floor remains on both 5m and 15m, with enhanced structure, confirmed impulse/pullback, opposing-zone room and net-R/R checks. 2h/4h are context only and never require directional support or automatically veto. 1m runs the separate IMPULSE FORECAST → PREPARED ENTRY ZONE → PULLBACK CONFIRMATION lifecycle and never votes in the five-family direction consensus; 1d remains context-only. Entry/SL/TP geometry is structural; fees, slippage and funding are included; TP2 Net R/R >=1.50. Profit protection activates after about +2% favorable price movement and is advisory only.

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

The authoritative lifecycle and mirrored LONG/SHORT scenarios are specified in both master trading specification files. The helper is integrated into MAIN, not a second scanner. It prepares the opposite entry zone before target touch, monitors fresh Last Price and requires a later closed 1m candle to confirm the pullback. Existing senior MTF, five-family 4/5, risk, structural SL/TP and Net RR gates remain in force. User execution remains manual. Implementation remains isolated on draft PR #55. On current HEAD bb33db18, focused regression #267 passed 308 tests (10 skipped, 14 subtests), and Position Risk and Reversal #326 passed 272 tests (10 skipped). Live Codespaces parity is not yet verified on bb33db18: sync run #228 is queued; last confirmed live-root parity was on 93d236cb. Historical/out-of-sample quality, live Telegram, Supabase read-only, Order Book equivalence and 24/7 soak remain release gates.


## Current scalping/Fibonacci policy amendment — 17 December 2026
The governing requirements are the current MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt plus SIGNAL_ACCURACY_UPGRADE_SPEC.md/.txt. The existing deterministic 1m forecast lifecycle remains the single implementation. Fibonacci retracement 0.382/0.500/0.618/0.786 is now optional confluence refinement against an already selected confirmed structure/liquidity target (maximum separation 0.30 ATR); it never creates direction or target independently. Forecast records levels and confluence usage. Missing/ambiguous swings leave the structural forecast unchanged. No zone touch alone confirms a trade; closed-candle pullback and mandatory MTF/risk gates remain. New branch: feat/fibonacci-entry-forecast-upgrade. This change is under regression and market replay validation; do not claim profitability or predictive improvement until out-of-sample results are measured.


Fibonacci Extension context levels 1.272 and 1.618 are exposed when confirmed swing anchors and ATR validity checks are available. They are context-only and cannot independently create direction, forecast target, TP, or signal. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted, not fabricated. Extensions remain context-only; structure and mandatory pullback/MTF/risk validation retain authority.