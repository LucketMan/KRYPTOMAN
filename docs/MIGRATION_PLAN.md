# KRYPTOMAN implementation and verification

## Target
Maintain a separate KRYPTOMAN deployment: repository `LucketMan/KRYPTOMAN`, Telegram bot `@KRYPTOMAN_AI_bot`, and its own Supabase project. The legacy KRYPTONITE agent/repository remains untouched.

## Controlling trading logic
Use the 14 December 2026 MASTER TRADING LOGIC & SYSTEM REQUIREMENTS. The required MTF gate is 5m+15m+30m agreement, 1h-or-4h support, 4/5 technical families with two intraday frames per family, two consecutive closed 5m confirmations and opposing-CHoCH vetoes. 1m is timing-only and 1d context-only. Entry/SL/TP geometry is structural; fees, slippage and funding are included; TP2 Net R/R >=1.50. Profit protection activates after about +2% favorable price movement and is advisory only.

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

A repository branch update does not automatically modify an already-open Codespace working tree. Synchronize the verified adaptation branch into `/workspaces/KRYPTOMAN` using Git in Codespaces. Preserve Runner credentials, local databases, ignored environment files and private user data.

## 16 December 2026 — reversal safeguard follow-up

The branch `fix/prevalidation-opposite-1m-v2` adds a pre-validation NO TRADE veto for an active opposite 1m event, in addition to the final Telegram enqueue guard. This branch is based on the latest `fix/position-risk-reversal` revision. Regression workflow `49780750047` passed: 249 tests passed, 10 skipped; Python compilation passed. Codespaces synchronization and live TP/reversal checks remain required before production use.
## 16 December 2026 — stale entry-card cancellation

A qualified opposite 1m event now cancels an unentered conflicting scenario card and sends `SCENARIO_CANCELLED`. If the user already opened manually, the actual fill remains monitorable with an explicit invalidation warning. Regression workflow `49782430172` passed: 252 tests passed, 10 skipped; Python compilation passed. Synchronize and restart the Codespace, then replay the TP and reversal incidents before production use.
## Codespaces snapshot repair

The repair was merged by PR #11 into `port/kryptoman-full-source` at `2a5d1560`, based on the exact Codespaces snapshot commit `e494c942`. CI run `49782939983` passed: 252 tests passed, 10 skipped; Python compilation passed. Pull `origin/port/kryptoman-full-source` and restart the running Codespace. Live Telegram/Bybit TP and reversal replay remains a release gate.
## Post-merge CI status

Regression run `49783858722` on `port/kryptoman-full-source` passed: 252 tests passed, 10 skipped; Python compilation passed. The separate Supabase workflow `49783858756` did not connect because `KRYPTOMAN_SUPABASE_DB_URL` was missing from the Actions environment. Recheck the repository secret separately; this does not change the passing trading regression result.