# KRYPTOMAN AI

KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. Its controlling trading policy is the 14 December 2026 master specification: [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md) (plain-text copy: [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt)).

It dynamically ranks up to 10 suitable contracts, scans eight timeframes, forms one unified LONG/SHORT/NO TRADE scenario per symbol, and monitors only positions explicitly confirmed by the user.

## Controlling trading rules

- Dynamic universe: up to 10 Bybit USDT perpetuals ranked by turnover, spread, executable depth, open-interest notional, activity and intraday suitability; no fixed-list fallback.
- Timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d. 1m is timing-only; strong opposite events (2+ families plus structural/participation/volatility evidence, or 3+ families plus candle/RSI/MACD confluence) block conflicting fresh entries and are rechecked before Telegram enqueue. 1d is context-only.
- Five independent technical families, capped at TREND 2.5, MOMENTUM 2.0, VOLATILITY/LOCATION 2.0, STRUCTURE 2.5 and PARTICIPATION 1.0.
- Require 4/5 same-side families, each supported by at least two intraday frames; 5m/15m/30m agreement; Trend + Momentum + Participation agreement independently on BOTH closed 5m and 15m; support from at least two senior frames among 1h/2h/4h including 1h or 4h; and two distinct contiguous completed 5m closes. Senior majority opposition blocks the candidate.
- Opposing CHoCH on 30m/1h/2h/4h individually vetoes; opposing CHoCH on both 5m and 15m also vetoes. Missing/stale required data means NO TRADE.
- Entry, SL and all three TPs must be structurally justified. Minimum price travel: TP1 0.30%, TP2 0.50%, TP3 1.00%. Include fees, slippage and funding; TP2 Net R/R >=1.50 after costs and tick rounding. No synthetic targets.
- Profit protection evaluates after roughly +2% favorable price movement and warns only on material net giveback plus a fresh technical threat. It never closes positions or changes SL automatically.
- Only one user-confirmed OPEN position per symbol is allowed. Once confirmed, that symbol is excluded from all new LONG/SHORT entry signals until the position is confirmed closed; its existing position monitor and risk/reversal alerts continue.
- TP alerts are fail-closed: each target must first be armed by a fresh Last Price on the unhit side, then crossed on a later quote. A first quote already beyond TP is baseline only and cannot trigger an immediate TP alert.
- Position reversal requires completed 5m/15m candles that started after the actual fill. Reversal state advances/clears only on a new 5m/15m snapshot; 1m-only updates cannot advance it.
- A position TP_HIT notification requires an observed fresh Last Price on the unhit side of the valid target, followed by a later crossing. A first quote already beyond the target cannot trigger an immediate TP alert.
- 1m early-market observations are recorded in the local market audit only and are never sent to Telegram. They remain a fail-closed veto against a conflicting fresh entry while active; they do not authorize an entry or independently advance an open-position reversal.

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
4. MAIN creates a unique position ID and monitors that position. The symbol is removed from new-entry scanning until confirmed closure. Stopping monitoring does not close the exchange position.

## Dedicated Telegram configuration

- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`
- `KRYPTOMAN_TELEGRAM_CHAT_ID`
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS` (optional)
- `KRYPTOMAN_TELEGRAM_POLLING=true`
- `KRYPTOMAN_TELEGRAM_STATE_DB=data/kryptoman_telegram.sqlite3`

Never paste tokens into chat or commit them to Git.

## Dedicated Supabase configuration

Set `KRYPTOMAN_SUPABASE_DB_URL` to the Session Pooler URI for the dedicated KRYPTOMAN Supabase project. Apply `supabase/migrations/0001_kryptoman_memory.sql` in its SQL Editor, then run `python tools/check_supabase.py`. Local SQLite remains the durable source while remote sync is queued/retried.

**Latest credential verification:** after the database password and GitHub Actions secret were updated, latest-branch Supabase check [49493394370](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49493394370) passed. PostgreSQL connected, required columns in `public.knowledge_memory` and `public.market_observations` were verified, and read permissions passed without modifying data.

## Verification status — 16 December 2026

- Current active source branch: `fix/position-risk-reversal`.
- Codespaces finalization run [49818857743](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49818857743): **PASS** — Codespace synchronized to `main` commit `d33ba8aa9d67a594d25338297f40b843225f2f68`; compilation passed; 237 tests passed, 10 skipped, 14 subtests passed. Telegram and Supabase read-only preflight checks both returned exit code 0.
- 1m early-warning suppression: `main.py` logs observations locally without queueing; `telegram.py` rejects `MARKET_EARLY_WARNING` at the gateway. Regression tests assert no Telegram delivery.
- Earlier Codespaces apply [49541564460](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49541564460) and Supabase check [49541564427](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49541564427) verified a previous source revision only. The latest post-entry TP fix is not yet verified in the active Codespace or live-tested through Telegram. The uploaded Codespaces snapshot reports an applied manifest at commit `011f3a20`, which predates the latest merge commit `f3d0f317`; therefore the workspace must be synchronized and rechecked.
- Strong-impulse branch CI passed 249 tests (10 optional skipped); active Codespace synchronization run `49825189699` applied 52 files from `main`, compilation passed, and 239 tests passed (10 skipped, 14 subtests).\n- Historical/backtest signal quality, live TP/reversal event verification and a sustained 24/7 run remain unverified. The system is not production-ready.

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
