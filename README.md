# CURRENT TRADING POLICY — 20 DECEMBER 2026 (AUTHORITATIVE)

**1m and 2m are fully excluded from runtime trading logic.** KRYPTOMAN scans and makes decisions only on 4h → 2h → 1h → 30m → 15m → 5m. Minute data cannot set direction, build or modify Entry Zone, affect SL/TP or risk, confirm, invalidate, delay, block or cancel a signal. No minute candle close, minute retest or separate minute lifecycle is required.

The existing MAIN pipeline forecasts the market scenario and structural pullback/retest Entry Zone from validated MTF structure, confirmed swings, liquidity/levels and volatility context. It must calculate the zone proactively before price reaches it, retain existing quality/data/MTF/risk filters, and re-evaluate or cancel only when the six primary timeframes invalidate the scenario. Telegram is reserved for final actionable LONG/SHORT cards; no interim status/zone approach/NO TRADE messages. Manual entry only; no exchange order execution, leverage or position sizing. This policy supersedes conflicting historical descriptions elsewhere in the repository.

# CURRENT ENTRY-ZONE POLICY — 20 DECEMBER 2026 (AUTHORITATIVE)

Direction is determined by the approved senior-first MTF analysis (4h → 2h → 1h → 30m → 15m → 5m) and existing technical-family, structure, data-quality and risk gates. A predictive limit-entry zone is calculated from validated MTF Support/Resistance and confirmed 5m+ swing structure. ATR is volatility-distance/zone-width context; Fibonacci is structural confluence only. A special counter-impulse, completed 1m/2m pattern, or local 1m pullback lifecycle is NOT a prerequisite to scenario creation or final LONG/SHORT approval.

1m/2m data, local liquidity and observed counter-moves may refine the zone or provide optional timing diagnostics; they cannot set direction, veto an otherwise approved MTF setup by themselves, or block a signal solely because a short local pattern did not form. The zone must be technically grounded, fresh, not already passed, and compatible with structural SL/TP, fees/slippage/funding estimate and minimum Net R/R. If no valid structural entry, invalidation, targets, or risk geometry exists, reject rather than invent levels.

The existing MAIN pipeline remains the only decision engine. Final approved LONG/SHORT cards are sent to Telegram with the structural entry zone; all internal NO TRADE/diagnostics and interim zone events remain off Telegram. Manual exchange entry only; no auto-execution, leverage or position sizing. All historical sections below are subordinate to this policy wherever wording conflicts. This policy change does not claim profitability or production readiness.

# KRYPTOMAN AI

KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. It uses public market data only and never places, modifies, or closes exchange orders.

The controlling trading specification is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md). The plain-text counterpart is [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt).

## Active trading approach

- Determine the main market direction from a weighted structure/MTF consensus in senior-first order: **4h → 2h → 1h → 30m → 15m → 5m**, with the highest directional weight on 4h and progressively lower weight toward 5m.
- The 5m/15m pair confirms execution of the already-established higher-timeframe bias; it cannot independently set or overturn global LONG/SHORT. If it disagrees with the weighted senior bias, no new signal is released.
- Calculate predictive Entry Zone from validated MTF Support/Resistance and confirmed 5m+ swing structure. 1m/2m, local liquidity and counter-moves may refine it, but are optional timing context and cannot block an approved MTF signal merely because a minute pattern is missing.
- For LONG, use a structural support/swing-low zone below price; for SHORT, use resistance/swing-high above price. Monitor freshness and structural invalidation; do not chase passed/expired zones.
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

The active entry-zone path is implemented inside existing MAIN: approved MTF direction → MTF structural Entry Zone → unchanged freshness/structure/financial/risk gates → final LONG/SHORT card. `impulse_forecast.py` is an optional diagnostic/timing helper only; its 1m/2m lifecycle cannot revoke final MTF approval, create direction, or send preliminary Telegram alerts.

## Safety boundaries

- Public Bybit market data only; no private exchange account or wallet access.
- No automatic execution, order modification/closure, position sizing or leverage setting.
- No LLM/Ollama/ChatGPT API in trading decisions.
- Never commit credentials, local databases, Runner credentials or runtime logs.
- Keep the separate KRYPTONITE project and repository unchanged.
