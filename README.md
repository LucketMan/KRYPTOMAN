# KRYPTOMAN AI

KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. Its controlling trading policy is the 14 December 2026 master specification: [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md) (plain-text copy: [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt)).

It dynamically ranks up to 10 suitable contracts, scans eight timeframes, forms one unified LONG/SHORT/NO TRADE scenario per symbol, and monitors only positions explicitly confirmed by the user.

## Controlling trading rules

- Dynamic universe: up to 10 Bybit USDT perpetuals ranked by turnover, spread, executable depth, open-interest notional, activity and intraday suitability; no fixed-list fallback.
- Timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d. 1m is timing-only; 1d is context-only.
- Five independent technical families, capped at TREND 2.5, MOMENTUM 2.0, VOLATILITY/LOCATION 2.0, STRUCTURE 2.5 and PARTICIPATION 1.0.
- Require 4/5 same-side families, each supported by at least two intraday frames; 5m/15m/30m agreement; 1h or 4h support; and two distinct contiguous completed 5m closes.
- Opposing CHoCH on 30m/1h/2h/4h individually vetoes; opposing CHoCH on both 5m and 15m also vetoes. Missing/stale required data means NO TRADE.
- Entry, SL and all three TPs must be structurally justified. Minimum price travel: TP1 0.30%, TP2 0.50%, TP3 1.00%. Include fees, slippage and funding; TP2 Net R/R >=1.50 after costs and tick rounding. No synthetic targets.
- Profit protection evaluates after roughly +2% favorable price movement and warns only on material net giveback plus a fresh technical threat. It never closes positions or changes SL automatically.
- Multiple positions on the same symbol and side are supported with unique IDs and independent persisted monitoring.

## Runtime modules

- `main.py` — dynamic universe, market scanner, unified MTF decision, structural scenario geometry, position and emergency monitoring.
- `telegram.py` — private-owner Telegram delivery, two-step signal tracking/entry confirmation, per-position monitoring controls.
- `decisions.py` — five capped independent technical families and deterministic preliminary scoring.
- `risk.py`, `emergency_risk.py` — public-market risk assessment and emergency monitoring.
- `orderbook.py` — optional WebSocket depth collector; fresh synchronized depth is bounded RISK context only, never a directional vote. Legacy-score equivalence awaits the user's reference implementation.
- `memory.py` — local-first SQLite memory with durable synchronization to the dedicated Supabase PostgreSQL database.
- `news.py`, `blockchain.py`, `whales.py` — optional public context sources; no standalone trade triggers.
- `data_validator.py`, `adapter.py`, `models.py`, `fibonacci.py`, `microstructure.py` — validated data contracts, structure, Fibonacci and public trade-flow analysis.

## Telegram workflow

1. Receive a concise confirmed setup card.
2. Press **ОТСЛЕЖИВАТЬ СИГНАЛ**.
3. After manually opening the exchange position, press **ОТКРЫЛ СДЕЛКУ** and enter the actual fill price.
4. MAIN creates a unique position ID and monitors that position. Stopping monitoring does not close the exchange position.

## Dedicated Telegram configuration

- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`
- `KRYPTOMAN_TELEGRAM_CHAT_ID`
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS` (optional)
- `KRYPTOMAN_TELEGRAM_POLLING=true`
- `KRYPTOMAN_TELEGRAM_STATE_DB=data/kryptoman_telegram.sqlite3`

Never paste tokens into chat or commit them to Git.

## Dedicated Supabase configuration

Set `KRYPTOMAN_SUPABASE_DB_URL` to the Session Pooler URI for the dedicated KRYPTOMAN Supabase project. Apply `supabase/migrations/0001_kryptoman_memory.sql` in its SQL Editor, then run `python tools/check_supabase.py`. Local SQLite remains the durable source while remote sync is queued/retried.

**Latest credential verification:** after the database password and GitHub Actions secret were updated, Supabase check run [49418771167](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49418771167) passed. PostgreSQL connected, required columns in `public.knowledge_memory` and `public.market_observations` were verified, and read permissions passed without modifying data. The check used revision `9619c7b65f675e3acc1a2f0374ea5daba7b9e4ea`; a repeat check against the latest branch revision is tracked in the audit.

## Latest verification status — 15 December 2026

- Latest branch offline verification at `2d0e1c5622ae9a9328879d8f5dec4c6c3a1a69f8`: **PASS**, 208 passed, 10 skipped.
- Telegram identity check: **PASS** for `@KRYPTOMAN_AI_bot` in the previous Codespaces apply run.
- Supabase PostgreSQL connection/schema: **PASS** after password reset on the previous source revision; latest-branch repeat check is pending.
- Historical/backtest quality, post-change live Telegram delivery and a sustained 24/7 run remain unverified. The system is not production-ready.

## Install and run

```bash
python -m pip install -r requirements.txt
python -m compileall -q .
python -m pytest -q
python main.py
```

A passing offline suite does not prove live Telegram, Supabase, historical signal quality or 24/7 stability. Do not treat the bot as production-ready until all live verification gates in [SPEC_COMPLIANCE_MATRIX.md](SPEC_COMPLIANCE_MATRIX.md) pass.

## Safety and project separation

- Public Bybit market data only. No private exchange account or wallet access.
- No automatic exchange execution, order modification/closure, position sizing or leverage recommendations.
- No LLM/Ollama/ChatGPT API in trading decisions.
- No real credentials, local SQLite databases, runner credentials or runtime logs in Git.
- Keep the original KRYPTONITE agent and its repository unchanged.
