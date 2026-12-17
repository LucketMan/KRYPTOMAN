# KRYPTOMAN — CURRENT IMPLEMENTATION & SPECIFICATION AUDIT

Audit date: 2026-12-17  
Repository: LucketMan/KRYPTOMAN  
Branch: fix/decouple-1m-direction-gate  
PR #57: OPEN / DRAFT / NOT MERGED (base: feat/fibonacci-entry-forecast-upgrade)  
Code change HEAD: c33d952142970baba89416794dbd96fbc71363f3 (1m timing-only direction-gate fix; code unchanged in subsequent documentation commits)  
Current documentation branch HEAD: aa48a8326da9f45ca2edbbcb417c7b634b28db7f  
PR base SHA: e9593a40749ed3435ee711fb8f9d550417c1f1a6; legacy GitHub main remains an older baseline.

## Truth and scope
This audit distinguishes code presence, automated regression coverage, documentation checks and market validation. Passing unit/regression tests is not proof of trading accuracy or profitability. This is the existing deterministic KRYPTOMAN engine; no parallel engine is introduced.

## Requirements matrix

| Requirement | Current code status | Test / remaining proof |
|---|---|---|
| Bybit USDT Perpetual public market data; deterministic Python; no LLM trading decision, order execution, wallet/private trading API, auto size/leverage | Enforced by architecture/config and existing safety tests; manual trade handling | Tests pass; inspect deployment secrets/scopes separately |
| 4H/2H global structure, levels, liquidity/room as context—not automatic direction veto | MTF reports and countertrend validation treat 1H/2H/4H as context | Unit/regression coverage; live market replay pending |
| 1H risk context and opposing zones | Included in MTF context/risk reporting | Live replay and calibration pending |
| 30M BOS/CHoCH/MSS control; confirmed opposing structure blocks | Existing structure gate blocks opposing confirmed BOS/CHoCH/MSS; direction alone is contextual | Regression coverage; real-time feed semantics pending |
| 15M mandatory directional/structure filter; 5M primary direction; two sequential closed 5M confirmations | Existing decision pipeline and hard gates | Regression passed; verify candle-close timing in shadow mode |
| 1M cannot independently choose LONG/SHORT; counter-impulse forecast and pullback refine timing only | Direction approval is independent of 1m pullback confirmation; existing 5m/15m, structure, family, costs and risk gates remain mandatory | Lifecycle tests passed; restart/disconnect and live data validation pending |
| Forecast → zone → approach once → exhaustion/pullback → full filters → confirmed | PREPARED/APPROACHING/WAITING_FOR_PULLBACK/CONFIRMED lifecycle; zone touch alone does not confirm | Lifecycle/dedupe/expiry tests; production delivery recovery pending |
| Fibonacci Retracement 0.382/0.500/0.618/0.786 from supplied confirmed swing anchors, confluence with structural target | Added in PR #56; ATR swing-size bounds and distance-to-existing-structural-target checks; Fib refines but cannot create direction/target | Focused tests passed; historical statistical effectiveness not tested |
| Fibonacci Extension 1.272/1.618 | Context diagnostics only; not direction, forecast target, TP or signal | Focused tests passed |
| EMA20/50/200, ADX/DI, RSI/MACD, ATR/VWAP/BB, structure and participation | Existing indicator/family engine; five independent families, four required; correlated indicators are not treated as separate families | Regressions passed; feature-level contribution/correlation study pending |
| Supertrend / Stochastic | Supertrend is present as auxiliary indicator context; not independently double-counted as a family vote. Stochastic is optional context, not a mandatory hard gate | No proof of incremental predictive value; keep non-authoritative pending tests |
| Order Book, OI, Funding, News, Blockchain, Whale data | Context/risk inputs; optional sources cannot independently create direction; missing optional data is not a directional vote | Availability, freshness and live feed quality need shadow validation |
| Market regime labels | Existing MAIN classifier returns TRENDING, TRANSITIONAL, RANGING, SIDEWAYS, VOLATILITY_COMPRESSION, VOLATILITY_EXPANSION, CHOPPY_CHAOTIC, UNKNOWN using closed 5m/15m diagnostics | Deterministic offline tests passed; thresholds/regime usefulness not calibrated historically |
| Impulse quality | Closed-candle 5m/15m price-action diagnostics propagated; internal heuristic uses body, speed/acceleration and RVOL; the 1m forecast remains an optional timing refinement; it is not a direction gate | Regression passed; full consumed-room/exhaustion composite and OOS calibration not established |
| False breakout | Conservative hard rejection pattern for confirmed BB breakout plus opposite close, rejection wick, weak body, weak participation/follow-through and no matching BOS/MSS | Positive/negative pattern tests passed; not a full multi-candle retest/hold classifier |
| Entry/SL/TP1/2/3 and costs | Existing structural/liquidity levels, ATR stop, 0.30/0.50/1.00% minimum travel floors (not synthetic targets), minimum Net TP2 R/R 1.50; taker fee/slippage constants; funding unavailable unless supplied | Unit checks; actual account fee tier, dynamic slippage/funding and market target hit order need replay |
| Setup Quality Score 0–100 | Present as uncalibrated component diagnostic with missing-input and false-breakout notes; cannot approve/veto or replace hard gates | Diagnostic contract regression passed; threshold/calibration deliberately not enabled |
| Zone expiry/invalidation/recalculation and conflict/dedupe | Existing lifecycle has expiry/invalidation, one-time approach, state persistence and cancellation events | Unit tests; multiple symbols/restart/live Telegram delivery still need soak |
| Telegram allowed messages, no NO TRADE/raw 1m/weak/conflicting/repeat alerts | Operational event formatter and lifecycle restrict forecast/approach/confirmed/cancel flows; internal diagnostics are not meant as user alerts | Formatter and focused regression passed; live delivery, queue recovery and exact runtime channel audit pending |
| Chronological backtest, independent OOS, old-vs-new, fee/slippage, win rate, expectancy, PF, net profit, DD, TP1-before-SL, MFE/MAE, zone forecast accuracy | NOT COMPLETED | Required before claiming improved accuracy/profitability |
| 24/7 soak, live Bybit shadow mode, Telegram, Supabase/restart recovery | NOT COMPLETED | Release validation still required |

## Known implementation limitations / follow-up
- Regime and Setup Quality Score thresholds are heuristic and uncalibrated; score is diagnostic-only.
- False-breakout detector is a conservative rejection pattern, not a full multi-candle failed-retest model. The 1m pullback lifecycle now requires a closed-candle exhaustion/rejection step followed by a separate closed candle breaking that step; a single strong bounce candle cannot confirm. This is a deterministic stricter heuristic, not a statistically validated entry model.
- Impulse quality does not yet have a validated comprehensive exhaustion/available-room model.
- Fee and slippage assumptions are constants; actual user tier and instrument-dependent execution costs are not measured.
- Historical chronological walk-forward and live shadow mode have not been completed.
- The current automated suite cannot prove signal profitability, timely forecasts, Bybit feed correctness, Telegram reliability or 24/7 operation.

## Exact-head verification
At source HEAD 73a3aa5f67ddbff7ae1041b9e1872e1b8d3d69c0:
- Codespace sync/full audit workflow 50148122135: SUCCESS.
- Focused regression 50148134547: SUCCESS.
- Position Risk/Reversal regression 50148134563: SUCCESS.
- Prior exact-head Codespace suite reported 314 passed, 10 skipped, 14 subtests, compile/import, MD/TXT audit and tracked-file hash parity PASS. The current docs-only commits must run fresh workflows again before their own exact-head validation is claimed.
- PR #57 remains open, draft and unmerged. Do not merge without explicit user approval.

## Preservation
Do not use git clean, blanket file deletion or destructive reset. Preserve .env/secrets, Supabase/SQLite/runtime state, runner installation, logs, 1.txt, artifacts, backups and virtualenv. Only remove generated caches when the maintenance workflow explicitly verifies its safe scope.

## Release gate
No production-ready, accuracy-improved or profitable claim until chronological out-of-sample backtest and controlled live shadow/soak evidence are recorded.

## 1m timing gate separation — code implemented; exact-head regression passed
On branch `fix/decouple-1m-direction-gate`, the final hard rejection requiring `impulse_forecast_state.status == CONFIRMED` has been changed to a timing warning. 1m remains unable to choose direction; its forecast/pullback lifecycle remains available for entry timing. The 5m/15m, two-closed-5m, 4/5 family, 30m structure, regime, false-breakout, financial scenario, fees/slippage and risk/reward gates are unchanged. Exact code-head focused regression passed (316 passed, 10 skipped, 14 subtests); Codespaces exact-HEAD sync, tracked-file hash parity, compile/import and master MD/TXT audit passed on the code head. A fresh sync was also completed after the documentation update; see the latest exact-HEAD verification below.


## Current 1m direction/timing contract — 17 December 2026
The 1m forecast state is not a prerequisite for final direction approval. If 1m timing is absent, waiting, stale or not confirmed, keep that status visible in diagnostics and do not call the pullback confirmed. Do not reject an independently valid MTF LONG/SHORT solely for that reason. All mandatory 5m/15m, two closed 5m candles, 4/5 family, 30m structural, data-quality, regime, financial, fee/slippage and risk gates remain fail-closed. No auto execution, wallet access, private trading endpoints, sizing or leverage.
