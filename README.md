# KRYPTOMAN AI — CURRENT SCALPING POLICY AND VERIFIED BRANCH

Normative source: `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt`.

## Direction policy
- **5m sets scalp direction; 15m must confirm it.** A neutral, missing or opposing 15m does not confirm.
- **30m is a structural check, not a directional vote.** Neutral is allowed. A confirmed opposite BOS/CHoCH/MSS blocks the setup.
- **1h is risk context, not a mandatory alignment.** An opposite 1h permits a countertrend scalp only with 5/5 families on BOTH 5m and 15m, two consecutive closed 5m confirmations, no blocking 30m structure, sufficient structural room and TP2 Net R/R >=1.50 after costs.
- **2h/4h are context only.** Neither must support the scalp direction; neither has automatic veto.
- **1m only forecasts the counter-direction impulse, prepares the entry zone and times the pullback.** It never decides LONG/SHORT.

## Entry lifecycle
LONG: forecast a downward 1m impulse → calculate structural target, LONG zone and invalidation → PREPARED ENTRY ZONE → zone touch → confirm impulse exhaustion → subsequent closed 1m pullback upward → all 5m/15m/30m, family and risk gates → LONG CONFIRMED.
SHORT is the mirrored sequence. Zone touch is not entry confirmation; the touch candle is excluded from pullback confirmation. Forecasts expire, invalidate, deduplicate and persist across restart.

## Verified source status — 17 December 2026
- Branch: `feat/1m-impulse-forecast-entry`; last independently verified HEAD: `5c557614962814eb98433a35eeb2eefa0f004c47`.
- Codespaces sync/full audit #50127145526: SUCCESS; exact HEAD; 66 tracked files, 0 missing, 0 different; 13 MD/TXT docs; compileall PASS; pytest 298 passed, 10 skipped, 14 subtests; master MD/TXT audit PASS; MAIN import PASS.
- Focused regression #50127165564: SUCCESS (298 passed, 10 skipped, 14 subtests). Position Risk/Reversal #50127165195: SUCCESS (271 tests, 10 skipped).
- Runtime files, temporary `1.txt`, artifacts, logs, SQLite/state, secrets and Runner files were preserved. `main` unchanged; PR #54 OPEN/DRAFT/UNMERGED.
- This documentation-only commit requires its own exact-HEAD sync/audit. Open release gates: out-of-sample quality, controlled Telegram delivery, read-only Supabase/restart recovery, Order Book equivalence and 24/7 soak.

Historical status snapshots below are archival and do not override the normative policy.

---

# KRYPTOMAN AI

KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. Its controlling trading policy is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md); [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt) is the plain-text counterpart.

The agent dynamically selects up to 10 suitable contracts, evaluates eight timeframes, forms one unified LONG/SHORT/NO TRADE decision per symbol, and monitors only positions explicitly confirmed by the user. NO TRADE and preliminary/developing observations are internal only. Telegram trade cards are LONG/SHORT only.

## Controlling trading rules

- Dynamic universe: up to 10 contracts ranked by turnover, spread, executable depth, open-interest notional, activity and intraday suitability. No fixed-list fallback.
- Timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. The 1m frame runs a separate deterministic micro-impulse forecast (impulse direction, structural target zone and invalidation) and confirms the subsequent pullback; it does not vote in the five-family MTF direction consensus. The 1d frame is context only.
- A counter-direction 1m impulse may prepare an entry when closed 5m and 15m agree and 30m has no confirmed opposite BOS/CHoCH/MSS. Neutral 30m is allowed. 1h opposition is a risk condition, not an automatic veto; it requires 5/5 families on both 5m and 15m. 2h/4h are context only and cannot veto by themselves.
- The 1m lifecycle is IMPULSE FORECAST → PREPARED ENTRY ZONE → ZONE APPROACH/TOUCH → PULLBACK CONFIRMATION. A downward 1m impulse prepares a LONG zone; an upward impulse prepares a SHORT zone. The target and invalidation must come from validated 1m structure/liquidity levels with ATR noise buffers; no arbitrary percentage target is allowed. A prepared zone is advisory, deduplicated and persisted; touch alone never confirms entry. If Last Price touches intrabar, the in-progress touch candle is excluded from confirmation; the first subsequent closed 1m candle must close beyond the touch candle's high (LONG) or low (SHORT) and beyond the prepared zone boundary to confirm the pullback. Final LONG/SHORT is withheld until that confirmation and every existing MTF, family, structure, financial and risk gate passes. User manually places the limit order in Bybit.
- Approved scenario monitoring sends one deduplicated Telegram alert when price first approaches/touches its entry zone, including current price and zone bounds. Scenario cancellation, expiry and missed-entry notices remain event-driven.
- The 1m forecast Telegram states are `PREPARED ENTRY ZONE`, `ENTRY ZONE APPROACHING` and `CANCELLED`; the final trade card is `LONG CONFIRMED` or `SHORT CONFIRMED`. No automatic order placement or fill inference is performed.
- After the user confirms an actual position fill, monitoring sends TP1/TP2/TP3 alerts only after a fresh Last Price is first observed on the unhit side and then crosses each target. Each target alert is one-shot; observed price reaching a target does not prove order fill or position closure.
- Five independent technical families: TREND (2.5), MOMENTUM (2.0), VOLATILITY/LOCATION (2.0), STRUCTURE (2.5), PARTICIPATION (1.0).
- A qualified entry requires 4/5 same-side families on both 5m and 15m, mandatory 5m/15m directional agreement, a valid 30m structural snapshot, independent Trend + Momentum + Participation confirmation on both closed primary frames, and two distinct contiguous completed 5m candles. If 1h opposes, all 5/5 families must align on both 5m and 15m. 2h/4h support is not required. Missing or stale required data fails closed.
- A confirmed opposite BOS/CHoCH/MSS on 30m or paired opposite CHoCH on both 5m and 15m vetoes the entry. Opposing 1h/2h/4h context is reported as risk, not an automatic veto. Final checks are repeated before Telegram enqueue.
- Entry, SL and TP1/TP2/TP3 must be structurally justified and include fees, slippage and funding. TP2 net R/R must be at least 1.50 after costs and tick rounding. No synthetic targets.
- TP notifications require a fresh Last Price observed on the unhit side followed by a later crossing. A first quote already beyond a target cannot trigger an immediate TP alert.
- Position reversal requires fresh post-entry closed 5m/15m evidence and full opposite MTF confirmation. EARLY, DEVELOPING, MARKET_UNCLEAR and cancelled states remain internal.
- Profit protection is advisory only. KRYPTOMAN never places, modifies or closes exchange orders.

## Runtime modules

- `main.py` — dynamic universe, scanner, unified MTF decision, structural scenario geometry and position monitoring.
- `decisions.py` — five capped technical families and preliminary scoring.
- `telegram.py` — private-owner delivery, signal tracking and manual entry confirmation.
- `risk.py`, `emergency_risk.py` — market risk and position-risk monitoring.
- `orderbook.py` — optional synchronized depth context; not a standalone directional vote.
- `memory.py` — local-first SQLite memory with queued synchronization to the dedicated Supabase database.
- `news.py`, `blockchain.py`, `whales.py` — optional contextual sources, never standalone trade triggers.
- `data_validator.py`, `adapter.py`, `models.py`, `fibonacci.py`, `microstructure.py` — validated data contracts and market-structure analysis.

## Telegram position workflow

1. Receive a qualified LONG or SHORT card.
2. Press **ОТСЛЕЖИВАТЬ СИГНАЛ**.
3. After manually opening the exchange position, press **ОТКРЫЛ СДЕЛКУ** and enter the actual fill price.
4. KRYPTOMAN tracks that confirmed position. It does not set leverage/size, execute orders, modify SL, or close positions. Stopping monitoring does not close an exchange position.

## Configuration

Telegram environment variables:
- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`
- `KRYPTOMAN_TELEGRAM_CHAT_ID`
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS` (optional)
- `KRYPTOMAN_TELEGRAM_POLLING=true`
- `KRYPTOMAN_TELEGRAM_STATE_DB=data/kryptoman_telegram.sqlite3`

Supabase:
- Set `KRYPTOMAN_SUPABASE_DB_URL` to the Session Pooler URI for the dedicated KRYPTOMAN Supabase project.
- Apply `supabase/migrations/0001_kryptoman_memory.sql` in the Supabase SQL Editor.
- Run `python tools/check_supabase.py` for the read-only connection/schema check.

Never paste credentials into chat or commit them to Git. GitHub Actions repository secrets do not automatically appear in an interactive Codespace terminal; see [TELEGRAM_SUPABASE_SETUP.md](TELEGRAM_SUPABASE_SETUP.md).

## Install, verify and run

```bash
python -m pip install -r requirements.txt
python -m compileall -q .
python -m pytest -q
python main.py
```

Run `python main.py` only when intentionally starting the agent. Compilation, imports and offline tests do not start it. A passing offline suite does not establish live signal quality, profitability, Telegram delivery, Supabase availability or 24/7 stability.

## Safety boundaries

- Public Bybit market data only; no private exchange account or wallet access.
- No automatic exchange execution, order modification/closure, position sizing or leverage recommendations.
- No LLM/Ollama/ChatGPT API in trading decisions.
- No real credentials, local SQLite databases, Runner credentials or runtime logs in Git.
- Keep the original KRYPTONITE agent and repository separate and unchanged.

## Historical verified repository and Codespaces snapshots

## HISTORICAL CODESPACES AUDIT SNAPSHOT — 17 DECEMBER 2026 (14:36 CET; NOT CURRENT HEAD)

Repository main at the time of that historical snapshot: `7fde37746566bb8cf6db816315a29a462b952991` (`docs: remove stale deployment notes and align audit references`). GitHub Apply run `50025840006` completed successfully on this exact SHA using self-hosted Runner `codespaces-696613`. Its logs confirm that 59 safe tracked project files were applied in place, live Codespaces Git HEAD was set to this SHA, core Python modules compiled, and the offline suite passed: 258 passed, 10 skipped, 14 subtests passed. The workflow did not start or stop MAIN. It preserved .git, secrets, Supabase/database data, project logs/artifacts, virtual environments, Runner installation and caches; no full-project backup was created. Only regenerable project caches were removed.

The automatic Finalize, Full Audit and Fresh Market Validation workflows for this SHA were SKIPPED because this Apply run did not invoke the Finalize workflow. Therefore, a fresh live-workspace file inventory/hash audit and latest-SHA market validation have not yet been completed by those workflows. Do not label the full Codespaces audit as PASS solely from Apply.

The previous fresh public Bybit validation run `50024403397` completed successfully on runtime baseline `bf061c12af0939d02f2bf53a83bf5711c8da9810`. That baseline's Python runtime and trading logic are unchanged in `7fde377`; the later commits are documentation/workflow maintenance. Report: 3 cycles, 12 symbols, 30 market reports, 4 directional candidates, 1 signal candidate and 1 final approved scenario; 29 no-trade/rejected, zero validation violations, 0 exchange orders, and 0 Telegram notifications (dry-run suppression). This is a smoke test of the pipeline, not evidence of signal profitability or live Telegram delivery.

RELEASE GATES STILL OPEN: fresh safe-file/hash audit against this exact SHA; historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled Telegram delivery and incident replay; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation. Offline tests and a successful dry-run do not certify profitability or production reliability. No real-money production approval is claimed.

Further audit detail and historical findings are recorded in [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md). The open requirements and evidence matrix are in [SPEC_COMPLIANCE_MATRIX.md](SPEC_COMPLIANCE_MATRIX.md). Runner storage rules are in [RUNNER_MAINTENANCE.md](RUNNER_MAINTENANCE.md).


## 1m impulse-forecast implementation status — feature branch

The current feature branch adds `impulse_forecast.py` as a deterministic state-machine helper called by the existing MAIN scan. It consumes validated 1m reports, confirmed swing/support/resistance/liquidity levels, ATR and the 5m/15m directional consensus and 30m structural check. It persists each forecast episode, sends one-shot prepared/approaching/cancelled events, and requires a later closed-candle pullback break before the final signal can pass. The forecast target is preferred as the entry candidate only after confirmation.

This implementation is isolated in `feat/1m-impulse-forecast-entry` and is not merged into `main`. Focused regression execution and the fresh Codespaces source/hash audit are release gates; do not treat a branch commit or an offline test as production approval.


## Current implementation status

The 1m forecast lifecycle is integrated into the existing MAIN pipeline. It prepares structural target/entry zones and invalidation, sends one-shot lifecycle events, checks live Last Price for touch/invalidation, excludes the touch candle, and requires a later closed 1m pullback candle. Final approval requires 5m direction, mandatory 15m confirmation, 30m structural validation, 4/5 families on both primary frames (5/5 on both if 1h opposes), structural SL/TP and Net R/R. 2h/4h are context only. The forecast helper is not a second scanner or bot.

Source HEAD 5c557614962814eb98433a35eeb2eefa0f004c47 was synchronized to the active Codespace and passed compileall, 298 pytest tests (10 skipped, 14 subtests), master MD/TXT audit and MAIN import. Focused regression #50127165564 and Position Risk/Reversal #50127165195 passed. This documentation-only commit requires its own exact-HEAD sync/audit. PR #54 remains draft/unmerged; main is unchanged. Live predictive quality and release gates remain open.
