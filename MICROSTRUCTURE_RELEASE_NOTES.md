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


# KRYPTOMAN — microstructure capabilities

- Bybit public recent-trade aggressor flow, signed volume delta and sampled CVD.
- CVD and volume delta are two views of one PARTICIPATION family, not separate votes.
- Keltner channel expansion contributes within VOLATILITY/LOCATION context.
- Confirmed liquidity sweeps and failed breakouts contribute within STRUCTURE.
- Volume Profile POC/VAH/VAL/HVN/LVN uses an OHLCV candle-range volume-distribution approximation (volume is allocated across each candle's Low–High range); it is not trade-level VPVR and remains context-only.
- Structural stop/target geometry retains noise buffers, minimum distances and net reward/risk checks.
- Order Book source code and WebSocket collector are active for the dynamically selected universe. Fresh, synchronized, symbol-matched depth imbalance is passed into bounded RISK context only; DECISIONS does not count it as a family or directional vote. The exact equivalence to the legacy scoring implementation still awaits comparison with the user's reference example. A missing/stale book cannot independently create LONG/SHORT or veto an otherwise valid technical setup.
- No private exchange endpoints or order execution.

## 17 December 2026 — Participation vote integrity

- DECISIONS now requires fresh Bybit aggressor trade-flow delta for a directional Participation vote.
- OHLCV candle direction and volume magnitude are context only; no fallback directional vote is allowed when trade flow is unavailable.
- Conflicting candle direction withholds the Participation vote.
- The 4/5 family threshold and all MTF gates are unchanged.
- Regression tests: tests/test_participation_trade_flow.py.


## 17 December 2026 — 1m impulse forecast inputs

The feature branch uses the existing 1m validated market report, confirmed local swing/support/resistance levels, liquidity context and ATR noise buffers to calculate a counter-direction impulse target and invalidation. Volume, VWAP, candle body/wicks, price speed and available trade-flow/order-book data are corroborating context; no single indicator can create a forecast. A missing structural target or invalidation fails closed. The helper is integrated into MAIN and does not add a separate scanner or directional family vote. Codespaces exact-HEAD audit and regression have passed on the current source baseline; the forecast helper remains integrated in MAIN.


## 17 December 2026 — 1m / 5m / 15m recent aggressor-flow integration

The existing recent-trade snapshot is now passed into microstructure analysis for 1m, 5m and 15m. The 1m Participation window is 60 seconds; 5m and 15m use a 300-second window. Freshness and minimum-trade validation remain enforced by analyze_trade_flow; missing/stale/insufficient flow contributes no directional Participation vote. Candle volume and colour remain context only. This supplies the 1m impulse classifier with short-window trade-flow context without adding a sixth family or allowing Order Book to vote directionally.

The 1m forecast lifecycle remains isolated in feature branch feat/1m-impulse-forecast-entry. Lifecycle regression, compile/import checks and exact live Codespaces hash parity have passed on HEAD 2a738d42 (sync #50128058684); no second scanner or bot is introduced.


## 17 December 2026 — current implementation and verification boundary

The 1m forecast helper is integrated into the existing MAIN scan and consumes validated 1m structure, swing/support/resistance and liquidity levels, ATR and corroborating volume/VWAP/trade-flow/order-book context. It does not create a sixth technical family or a parallel engine. The lifecycle sends PREPARED ENTRY ZONE, one-shot ENTRY ZONE APPROACHING and CANCELLED events; fresh Last Price is checked for live approach/touch/invalidation, while final pullback confirmation requires a later closed 1m candle. Forecast statistics are persisted per symbol. Existing MTF/4-of-5/final risk and structural SL/TP gates remain mandatory. No orders are placed automatically.

Verification updated 17 December 2026: on branch HEAD 93d236cb9f586e4c614e1308e53447da6d8183e4, focused regression run #262 passed 308 tests (10 skipped, 14 subtests), Position Risk and Reversal run #321 passed 272 tests (10 skipped), and live Codespaces sync/audit run ID 50112720501 passed. The live Codespace HEAD exactly matches the branch. Its full pytest passed 308 tests (10 skipped, 14 subtests), MAIN import and compile passed, and all 66 tracked files matched (13 tracked MD/TXT documents; no missing or differing files). These are offline/regression and synchronization checks, not profitability or 24/7 production proof. PR #54 remains draft/unmerged; main is unchanged.

## Current verification boundary — 17 December 2026

- Last verified HEAD: 2a738d42c4ca9449f1a14de02f14b5563178f0ce; Codespaces sync/full audit #50128058684 SUCCESS, 66 tracked files, 0 missing/0 different, 13 MD/TXT documents, compileall PASS, 298 passed / 10 skipped / 14 subtests, MD/TXT audit and MAIN import PASS.
- Focused regression #50128070237 PASS; Position Risk/Reversal #50128070296 PASS (271 tests / 10 skipped).
- The current MTF policy is 5m direction + mandatory 15m confirmation; 30m structural check with neutral allowed; 1h risk context with enhanced 5/5 families on both primary frames if opposed; 2h/4h context only; 1m forecast and entry timing only.
- PR #54 remains draft/unmerged; main unchanged. Historical predictive quality, Telegram, Supabase/restart, Order Book equivalence and 24/7 soak remain release gates. Tests do not establish profitability or production readiness.

## 17.12.2026 — Scalping timeframe policy
- 5m is the primary scalp direction; 15m is mandatory confirmation.
- 30m is a structural check; neutral is allowed; confirmed opposite BOS/CHoCH/MSS blocks.
- 1h is a risk context. Opposite 1h does not automatically veto, but requires 5/5 primary family alignment on both 5m and 15m.
- 2h/4h are context only and have no automatic veto. 1m remains forecast/entry timing only.
- This policy is implemented in the existing MAIN pipeline on verified source HEAD 2a738d42c4ca9449f1a14de02f14b5563178f0ce; Codespaces sync/audit #50128058684, focused regression #50128070237 and Position Risk #50128070296 passed. The helper is integrated in MAIN; no second scanner or bot is used. Live predictive quality and production release gates remain open.
