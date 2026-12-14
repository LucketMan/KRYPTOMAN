# KRYPTOMAN AI

KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. It dynamically ranks the active market universe, scans up to 10 suitable contracts across eight timeframes, forms one unified LONG/SHORT/NO TRADE scenario per symbol, and monitors positions explicitly confirmed by the user.

It uses public market data only. It does not access private Bybit accounts, place or manage exchange orders, calculate position size, or recommend leverage. No LLM/Ollama service is used in trading decisions. All real trading actions remain manual.

## Runtime modules

- `main.py` — dynamic universe, market scanner, unified MTF decision, scenario geometry, position and emergency monitoring.
- `telegram.py` — private-owner Telegram delivery, two-step signal tracking/entry confirmation, per-position monitoring controls.
- `decisions.py` — five capped independent technical families and deterministic preliminary scoring.
- `risk.py`, `emergency_risk.py` — public-market risk assessment and independent emergency monitoring.
- `orderbook.py` — optional WebSocket depth collector; fresh validated depth imbalance is used only as bounded RISK context, never as a directional family or standalone LONG/SHORT signal. Legacy-score equivalence awaits the user's reference implementation.
- `memory.py` — local-first SQLite memory with durable synchronization to the dedicated Supabase PostgreSQL database.
- `news.py`, `blockchain.py`, `whales.py` — optional public context sources; they cannot independently create a trade signal.
- `data_validator.py`, `adapter.py`, `models.py`, `fibonacci.py`, `microstructure.py` — validated data contracts, structure, Fibonacci and public trade-flow analysis.

## Controlling trading policy — 14 December 2026

- Dynamically rank up to 10 Bybit USDT perpetuals by turnover, spread, executable depth, OI notional and activity. No fixed-list fallback.
- Timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d. 1m is timing-only; 1d is context-only.
- Five independent technical families, maximum total 10 points: TREND 2.5, MOMENTUM 2.0, VOLATILITY/LOCATION 2.0, STRUCTURE 2.5, PARTICIPATION 1.0.
- Require 4/5 same-side families, each confirmed across at least two intraday frames; 5m/15m/30m must agree; 1h or 4h must support; two consecutive closed 5m candles must confirm.
- Opposing CHoCH on 30m/1h/2h/4h individually blocks a new setup; opposing CHoCH on both 5m and 15m also blocks. Missing/stale core data means NO TRADE.
- Entry must be structural (Support/Resistance or Fibonacci); SL must be justified by structure/ATR/noise; TP1/2/3 must be real structural levels.
- Minimum price travel: TP1 0.30%, TP2 0.50%, TP3 1.00%. Include fees, slippage and funding; TP2 net R/R >=1.50 after costs and tick rounding. No synthetic targets.
- Profit protection evaluates after roughly +2% favorable price movement; meaningful net giveback must coincide with fresh opposing-flow, CHoCH or developing-reversal evidence before an alert. It never closes positions or changes SL automatically.
- Multiple positions on the same symbol are supported, each with a unique ID and independent monitoring.

## Telegram workflow

1. Receive a concise confirmed setup card.
2. Press **ОТСЛЕЖИВАТЬ СИГНАЛ** to reveal the entry-confirmation button.
3. Only after manually opening the position, press **ОТКРЫЛ СДЕЛКУ** and enter the actual fill price.
4. MAIN monitors that specific position ID. Stopping monitoring does not close the position.

## Dedicated Telegram configuration

- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`
- `KRYPTOMAN_TELEGRAM_CHAT_ID`
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS` (optional)
- `KRYPTOMAN_TELEGRAM_POLLING=true`
- `KRYPTOMAN_TELEGRAM_STATE_DB=data/kryptoman_telegram.sqlite3`

Never paste tokens into chat or commit them to Git.

## Dedicated Supabase configuration

Set `KRYPTOMAN_SUPABASE_DB_URL` to the Session Pooler URI for the dedicated KRYPTOMAN Supabase project. Apply `supabase/migrations/0001_kryptoman_memory.sql` in its SQL Editor, then run `python tools/check_supabase.py`. Local SQLite remains the durable source while remote sync is queued/retried.

The latest connection attempt reached the IPv4 Session Pooler but authentication was rejected for effective user `postgres`; Supabase connectivity/schema is not yet certified.

## Install and run

```bash
python -m pip install -r requirements.txt
python -m compileall -q .
python -m pytest -q
python main.py
```

A passing offline suite does not prove live Telegram, Supabase, historical signal quality or 24/7 stability.

## Safety

- No automatic exchange execution or private account access.
- No wallet access, position sizing or leverage recommendations.
- No real credentials, local SQLite databases, runner credentials or runtime logs in Git.
- Keep the original KRYPTONITE agent and its repository unchanged.
