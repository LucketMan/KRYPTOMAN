# KRYPTOMAN AI — current repository guide

- Trading requirements are controlled only by MASTER_TRADING_SPEC.md and its plain-text counterpart MASTER_TRADING_SPEC.txt.
- Current code, test, PR and Codespace verification status is centralized in SCALPING_IMPLEMENTATION_AUDIT.md/.txt. Do not copy dated status snapshots into README or other operational docs.
- PR #56 feature branch remains draft/unmerged unless the repository state explicitly changes. Exact current verified SHA is f1e237963550928ba991865173beb1be7463f766; full Codespace sync/audit and 314-test suite are green. Current evidence and remaining market validation gates are recorded only in SCALPING_IMPLEMENTATION_AUDIT.md/.txt.
- This project remains deterministic Python analysis only: manual user execution, no private exchange trading API, no LLM trading decisions, no automatic sizing or leverage selection.


KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. Its controlling trading policy is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md); [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt) is the plain-text counterpart.

The agent dynamically selects up to 10 suitable contracts, evaluates eight timeframes, forms one unified LONG/SHORT/NO TRADE decision per symbol, and monitors only positions explicitly confirmed by the user. NO TRADE and preliminary/developing observations are internal only. Telegram trade cards are LONG/SHORT only.

## Controlling trading rules

- Dynamic universe: up to 10 contracts ranked by turnover, spread, executable depth, open-interest notional, activity and intraday suitability. No fixed-list fallback.
- Timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. The 1m frame runs a separate deterministic micro-impulse forecast (impulse direction, structural target zone and invalidation) and may refine the entry timing when a valid pullback is observed; it does not vote in the five-family MTF direction consensus and its missing/unconfirmed pullback cannot veto an independently approved direction. The 1d frame is context only.
- A counter-direction 1m impulse may prepare an entry when closed 5m and 15m agree and 30m has no confirmed opposite BOS/CHoCH/MSS. Neutral 30m is allowed. 1h opposition is a risk condition, not an automatic veto; retain the 4/5 family floor on both 5m and 15m and enforce enhanced structure, two closed-5m confirmations, opposing-zone room and net-R/R checks. The 1m pullback is optional timing refinement, not a direction-approval gate. 2h/4h are context only and cannot veto by themselves.
- The 1m lifecycle is IMPULSE FORECAST → PREPARED ENTRY ZONE → ZONE APPROACH/TOUCH → PULLBACK CONFIRMATION. A downward 1m impulse prepares a LONG zone; an upward impulse prepares a SHORT zone. The target and invalidation must come from validated 1m structure/liquidity levels with ATR noise buffers; no arbitrary percentage target is allowed. A prepared zone is advisory, deduplicated and persisted; touch alone never confirms entry. If Last Price touches intrabar, the in-progress touch candle is excluded from confirmation; the first subsequent closed 1m candle must close beyond the touch candle's high (LONG) or low (SHORT) and beyond the prepared zone boundary to confirm the pullback. The 1m pullback confirmation refines timing only; final LONG/SHORT may be approved without it when every independent MTF, family, structure, financial and risk gate passes. Never label unconfirmed 1m timing as confirmed. User manually places the limit order in Bybit.
- Approved scenario monitoring sends one deduplicated Telegram alert when price first approaches/touches its entry zone, including current price and zone bounds. Scenario cancellation, expiry and missed-entry notices remain event-driven.
- The 1m forecast Telegram states are `PREPARED ENTRY ZONE`, `ENTRY ZONE APPROACHING` and `CANCELLED`; the final trade card is `LONG CONFIRMED` or `SHORT CONFIRMED`. No automatic order placement or fill inference is performed.
- After the user confirms an actual position fill, monitoring sends TP1/TP2/TP3 alerts only after a fresh Last Price is first observed on the unhit side and then crosses each target. Each target alert is one-shot; observed price reaching a target does not prove order fill or position closure.
- Five independent technical families: TREND (2.5), MOMENTUM (2.0), VOLATILITY/LOCATION (2.0), STRUCTURE (2.5), PARTICIPATION (1.0).
- A qualified entry requires 4/5 same-side families on both 5m and 15m, mandatory 5m/15m directional agreement, a valid 30m structural snapshot, independent Trend + Momentum + Participation confirmation on both closed primary frames, and two distinct contiguous completed 5m candles. If 1h opposes, the 4/5 floor remains on both 5m and 15m, with enhanced structure and risk checks. 2h/4h support is not required. Missing or stale required data fails closed.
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

## Repository verification
See SCALPING_IMPLEMENTATION_AUDIT.md for current verification evidence and SPEC_COMPLIANCE_MATRIX.md for requirement-by-requirement status. Historical CI/Codespace snapshots are not duplicated here.

## Current scalping and entry forecast implementation

The existing MAIN pipeline owns direction, MTF alignment, family votes, risk and final approval. The deterministic impulse_forecast.py helper manages the 1m counter-impulse preparation, entry zone, approaching/touch state, invalidation, expiry and closed-candle pullback lifecycle. A zone touch alone is not confirmation; the final scenario must still pass mandatory 5m/15m, structure, two closed 5m candles, risk and Net R/R gates.

Fibonacci Retracement 0.382/0.500/0.618/0.786 is optional confluence against a confirmed swing and already selected structural/liquidity target; it cannot create direction or target independently. Extensions 1.272/1.618 remain context-only. Prepared Telegram zone messages show Fib diagnostics only when available.

MAIN now emits explicit closed-primary market regime labels, false-breakout rejection diagnostics and an internal 0–100 Setup Quality Score. The score is heuristic, uncalibrated, diagnostic-only and cannot approve a signal. False-breakout rejection requires a combined closed-candle rejection pattern; this is not yet a full multi-candle retest/hold classifier.

Offline regression is green on the exact SHA recorded in SCALPING_IMPLEMENTATION_AUDIT.md. This does not establish historical predictive improvement, live Telegram delivery, profitability or production readiness.

## Current scalping/Fibonacci policy amendment — 17 December 2026
The only governing trading specification is MASTER_TRADING_SPEC.md; MASTER_TRADING_SPEC.txt is its plain-text counterpart. No separate signal-upgrade specification is maintained. The existing deterministic 1m forecast lifecycle remains the single implementation. Fibonacci retracement 0.382/0.500/0.618/0.786 is now optional confluence refinement against an already selected confirmed structure/liquidity target (maximum separation 0.30 ATR); it never creates direction or target independently. Forecast records levels and confluence usage. Missing/ambiguous swings leave the structural forecast unchanged. No zone touch alone confirms a trade; a later closed-candle 1m pullback may refine timing but is not a prerequisite for direction approval, which remains governed by mandatory MTF/risk gates. New branch: feat/fibonacci-entry-forecast-upgrade. This change is under regression and market replay validation; do not claim profitability or predictive improvement until out-of-sample results are measured.


Fibonacci Extension context levels 1.272 and 1.618 are also exposed by the existing forecast when confirmed swing anchors and ATR validity checks are available. They are diagnostic potential objective/context references only: they cannot create a trade direction, forecast target, TP, or signal on their own. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE now carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted rather than presented as a signal. Extension values are explicitly context-only; structure and mandatory pullback/MTF/risk validation remain authoritative.