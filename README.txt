# STRICT CURRENT POLICY — 20 DECEMBER 2026 — FULL MINUTE-FRAME EXCLUSION

The only active trading frames are **4h → 2h → 1h → 30m → 15m → 5m**. 1m and 2m are
fully excluded, including optional refinement/context: they are not fetched or analyzed
for trade decisions and cannot influence direction, forecast, Entry Zone, confluence,
ATR/zone width, SL/TP, risk, confirmation, invalidation, signal release, delay, block,
cancel, Telegram or scenario state. No 1m→2m aggregation, minute lifecycle, candle-close
wait, minute retest or counter-impulse requirement exists. All later legacy sections in
this document that mention minute-frame trading inputs or minute confirmation are
historical only and superseded by this block.

MAIN is the sole engine. It proactively forecasts a structurally plausible pullback/retest
zone from validated six-frame MTF structure, confirmed 5m+ swings, support/resistance,
BOS/CHoCH/MSS, liquidity levels and volatility context. Entry Zone, structural SL and
real structural TP are calculated before price touches the zone; zone touch is not a
publication prerequisite. Preserve existing quality/data/MTF/risk filters. Telegram emits
only final actionable LONG/SHORT cards; user manually opens trades. No auto execution,
wallet access, leverage or position sizing. Do not claim production readiness or
profitability solely from unit tests.

---

# KRYPTOMAN AI — CURRENT POLICY (20 DECEMBER 2026)

## Trading timeframe policy

The only active trading-analysis timeframes are **4h → 2h → 1h → 30m → 15m → 5m**.
The runtime does not fetch or analyze 1m/2m candles. Minute frames cannot determine
LONG/SHORT direction, forecast the move, create/change Entry Zone, affect SL/TP or
risk, confirm/reject a setup, invalidate a scenario, or delay/block/cancel a signal.
No minute candle close, minute retest, 1m-to-2m aggregation or separate minute
entry lifecycle is allowed.

## Predictive scenario and entry zone

MAIN is the single decision engine. It should forecast likely direction from validated
senior-first MTF structure, BOS/CHoCH/MSS, swings, support/resistance, liquidity and
technical-family evidence; estimate the likely pullback/retest; and calculate a
structurally grounded Entry Zone, SL and TP before price reaches that zone. A zone
touch is not a prerequisite for creating or publishing the planned scenario. Recheck
freshness and invalidate/recalculate only from the six active timeframes. Preserve
existing data-validation, MTF, structural, financial and risk filters; do not loosen
them to increase signal count or invent targets when structure is absent.

## Correction / counter-impulse context

KRYPTOMAN forecasts a probable correction, counter-impulse or retest using validated
structure on the six primary frames only, and uses that to plan the future pullback
Entry Zone. This is structural MTF forecast context, not a 1m/2m impulse engine or
minute-based confirmation lifecycle. The scenario and zone are calculated before
price must touch them; a final approved LONG/SHORT is not held for a later retest.

## Telegram and manual trading

Telegram scanner output is only a final actionable LONG or SHORT card containing
symbol, direction, Entry Zone, entry reference, SL, TP1/TP2/TP3, rationale and
scenario/structure levels. No NO TRADE, WATCH, DEVELOPING, EARLY MOVEMENT, zone
approach or intermediate confirmation messages are sent to the user. Deduplication,
stale-scenario and conflict protections remain. The user manually opens trades.
No exchange order execution, wallet/private account access, leverage or position
sizing is performed by KRYPTOMAN.

## Architecture and verification

- `main.py`: sole market scanner, MTF aggregation, predictive scenario, entry zone,
  unchanged final data/structure/risk gates, Telegram signal lifecycle and position monitor.
- `decisions.py`: deterministic technical-family analysis.
- `impulse_forecast.py`: legacy API compatibility only; minute forecast is disabled.
- `risk.py`, `emergency_risk.py`: risk checks; no minute inputs.
- `telegram.py`: final signals and user-confirmed position controls.
- `adapter.py`, `models.py`, `data_validator.py`: validated data/model contracts.

Run offline checks:
```bash
python -m compileall -q .
python -m pytest -q
```
Tests passing do not prove profitability, live market access, Telegram delivery or
24/7 reliability. Do not start live runtime until the exact current commit has passed
the full Codespaces audit and regression suite.

The current authoritative detailed specification is `MASTER_TRADING_SPEC.md` and
its plain-text counterpart. Historical audit reports retain findings from the old
runtime and are not proof that the new policy has passed.
