# KRYPTOMAN AI

KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. It uses public market data only and never places, modifies, or closes exchange orders.

The controlling trading specification is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md). The plain-text counterpart is [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt).

## Active trading approach

- Determine the main market direction from structure and MTF agreement in this order: **4h → 2h → 1h → 30m → 15m → 5m**.
- Use 1m only to identify a local counter-impulse/correction, confirmed local swing extremes, liquidity interaction and a more precise limit-entry zone. 1m never decides the main LONG/SHORT direction.
- For a main LONG, look for a local SHORT correction; for a main SHORT, look for a local LONG correction.
- Build Entry Zone from confirmed structure, swing levels, liquidity, Support/Resistance, ATR/volatility and Fibonacci only when structurally confirmed. No fixed universal retracement, arbitrary levels or ATR-only entry.
- Keep existing MTF, technical-family, participation, data-quality, structural, liquidity and risk gates strict. Do not loosen them to increase signal count.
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

## Safety boundaries

- Public Bybit market data only; no private exchange account or wallet access.
- No automatic execution, order modification/closure, position sizing or leverage setting.
- No LLM/Ollama/ChatGPT API in trading decisions.
- Never commit credentials, local databases, Runner credentials or runtime logs.
- Keep the separate KRYPTONITE project and repository unchanged.
