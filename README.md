# KRYPTOMAN AI

KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. It uses public market data only and never places, modifies, or closes exchange orders.

The controlling trading specification is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md). The plain-text counterpart is [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt).

## Active trading approach

- Determine the main market direction from a weighted structure/MTF consensus in senior-first order: **4h → 2h → 1h → 30m → 15m → 5m**, with the highest directional weight on 4h and progressively lower weight toward 5m.
- The 5m/15m pair confirms execution of the already-established higher-timeframe bias; it cannot independently set or overturn global LONG/SHORT. If it disagrees with the weighted senior bias, no new signal is released.
- Use 1m only to identify a local counter-impulse/correction, confirmed local swing extremes, liquidity interaction and a more precise limit-entry zone. 1m has no vote in main direction.
- For a main LONG, detect and validate a local SHORT counter-impulse/correction; for a main SHORT, detect and validate a local LONG counter-impulse/correction. A final scanner signal is permitted only when that 1m counter-impulse is classified as corrective and a real local swing/liquidity-based limit zone is ready. Generic S/R or Fibonacci cannot substitute for a missing 1m correction-entry anchor.
- Build Entry Zone from confirmed structure, swing levels, liquidity, Support/Resistance, ATR/volatility and Fibonacci only when structurally confirmed. No fixed universal retracement, arbitrary levels or ATR-only entry.
- Require all six working timeframes (4h/2h/1h/30m/15m/5m), agreement between 5m and 15m, at least 4/5 technical families on the execution pair, and senior support from at least two of 1h/2h/4h including 1h or 4h. Preserve structural vetoes and all existing data-quality, liquidity and risk gates; do not loosen them to increase signal count.
- Telegram scanner messages are final LONG/SHORT cards only. No early warnings, prepared-zone messages, entry-approach reminders or intermediate correction confirmations.
- All orders and position actions remain manual. Position monitoring begins only after the user confirms an actual fill.

## Runtime architecture

- `main.py` — market scanner, MTF aggregation, scenario construction, final gates and position monitoring.
- `decisions.py` — deterministic five-family technical analysis.
- `fibonacci.py`, `microstructure.py` — structural and volatility context.
- `risk.py`, `emergency_risk.py` — scenario and position risk.
- `telegram.py` — final signal cards, owner controls and user-confirmed position events.
- `memory.py` — local-first memory/history and synchronization.
- `orderbook.py`, `news.py`, `blockchain.py`, `whales.py` — contextual inputs; they do not independently set trade direction.
- `adapter.py`, `models.py`, `data_validator.py` — shared contracts and validation.

## Install, verify and run

```bash
python -m pip install -r requirements.txt
python -m compileall -q .
python -m pytest -q
python main.py
```

Run `python main.py` only when intentionally starting the agent. Compilation and offline tests do not start the bot. Passing tests do not establish profitability, live signal quality, Telegram delivery, Supabase availability or 24/7 stability.

The active correction-entry path is implemented inside `main.py`: validated 1m counter-impulse → confirmed local swing/liquidity candidate → structural limit-entry zone → full MTF, structural, cost and risk validation. `impulse_forecast.py` remains an inactive historical helper and must not be reconnected as a parallel engine or a Telegram intermediate-event source.

## Safety boundaries

- Public Bybit market data only; no private exchange account or wallet access.
- No automatic execution, order modification/closure, position sizing or leverage setting.
- No LLM/Ollama/ChatGPT API in trading decisions.
- Never commit credentials, local databases, Runner credentials or runtime logs.
- Keep the separate KRYPTONITE project and repository unchanged.


## T3 entry-timing specification (19.12.2026)

The master trading spec now includes a bounded proactive pullback-entry requirement: internal correction forecast after MAIN direction approval, 1m/2m timing-only data, structure-derived Entry Zone, continuation confirmation, a maximum 120-second search window, scenario expiry/invalidation and final-only scanner Telegram. This is a target specification, not a claim that the runtime implementation or Codespace has already been updated. Check the current audit/release status before starting the scanner.


### Implementation status — T3 integration branch

Current partial integration in the existing MAIN pipeline: Bybit 2m candles are collected as entry-timing context only (not a directional MTF vote). Approved scenarios are kept internal while price is outside their structure-derived Entry Zone. The 120-second window is anchored to the wall-clock first creation, and scenario identity no longer changes when rolling entry/SL/TP estimates change. Zone touch alone is not an entry trigger: Telegram requires a fresh explicit continuation-confirmation field from the existing report layer, while the existing final MTF, critic, financial scenario, position-conflict and pre-Telegram market gates remain mandatory. Expiry and waiting states are logged; regression tests cover timing bounds, stable scenario identity, 2m directional isolation and no alert on zone touch alone.

2m timing stream is now retained in unified MAIN reports with its price, ATR, closed-candle timestamp and 1m/2m swing diagnostics. It is explicitly marked internal-only (`forecast_is_signal=false`, `telegram_allowed=false`) and is skipped by weighted MTF scoring. This is diagnostic integration, not yet a live proactive correction/confirmation producer.

**Still incomplete / not release-ready:** the producer of explicit continuation-confirmation evidence is not yet integrated with live 1m/2m candle monitoring; proactive correction forecasting before the zone, dedicated candle freshness validation, invalidation on higher-timeframe structural break, restart/re-entry lifecycle behavioral tests and actual CI execution remain outstanding. Codespace sync is not verified. Do not start the bot as if full T3 were complete.
