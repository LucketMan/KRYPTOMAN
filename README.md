# KRYPTOMAN AI

KRYPTOMAN is a Python-only analytical assistant for Bybit USDT linear perpetual markets. It scans up to 10 eligible contracts, combines eight timeframes into one scenario per symbol, and sends approved LONG/SHORT scenarios and NO TRADE outcomes through the dedicated Telegram bot **@KRYPTOMAN_AI_bot**.

It uses public market data only. It does not access private Bybit accounts, place or manage exchange orders, or require an LLM/Ollama service. Every position is opened and closed manually by the user.

## Runtime modules

- `main.py` — scanner, scenario aggregation, monitoring and orchestration.
- `telegram.py` — dedicated Telegram delivery, private-owner authorization, commands and inline callbacks.
- `memory.py` — local-first SQLite memory with durable synchronization to the dedicated Supabase PostgreSQL database.
- `news.py` — public crypto news collection and deterministic analysis.
- `orderbook.py` — retained for isolated tests/maintenance, but not started or used by MAIN; Order Book is disabled by user.
- `data_validator.py`, `adapter.py`, `models.py` — validated data contracts.
- `decisions.py`, `risk.py`, `emergency_risk.py` — multi-timeframe decisions and market-risk controls.
- `fibonacci.py`, `microstructure.py` — structure, Fibonacci and public trade-flow context.
- `blockchain.py`, `whales.py` — optional public on-chain context; blockchain autostart is disabled by default.

## Market and signal policy

- Universe: up to 10 eligible Bybit USDT linear perpetual contracts.
- Timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d.
- One coherent combined scenario per symbol; at least 4 of 5 independent technical evidence families must align.
- 5m/15m/30m must agree; at least 1h or 4h must support direction. 1m is timing-only; 1d is context-only.
- Order book, news, derivatives, blockchain and whale activity are supporting context and cannot independently create a trade signal.
- Structural targets only: TP1 >= 0.30%, TP2 >= 0.50%, TP3 >= 1.00%, with net reward/risk >= 1.50 after costs. If the structure or data quality is insufficient, the result is NO TRADE.
- A signal or entry-zone touch is not a position. Manual confirmation and the actual fill price are required before position monitoring begins.

## Dedicated Telegram configuration

Set these environment variables in the KRYPTOMAN Codespace (or deployment secret store):

- `KRYPTOMAN_TELEGRAM_BOT_TOKEN` — token belonging to **@KRYPTOMAN_AI_bot**.
- `KRYPTOMAN_TELEGRAM_CHAT_ID` — positive numeric private chat ID for the owner.
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS` — optional comma-separated owner user IDs; for a private chat, leaving it empty restricts commands to the configured private chat owner.
- `KRYPTOMAN_TELEGRAM_POLLING=true`.
- `KRYPTOMAN_TELEGRAM_STATE_DB=data/kryptoman_telegram.sqlite3`.

The runtime accepts only the prefixed KRYPTOMAN variables; it will not fall back to credentials from another bot. Never paste the bot token into chat or commit it to Git.

## Dedicated Supabase configuration

Set `KRYPTOMAN_SUPABASE_DB_URL` to the PostgreSQL connection string for the **KRYPTOMAN Supabase project**, using the Supabase database password in the URI-encoded connection string. This variable is intentionally separate; the runtime will not fall back to a generic or legacy database URL. The runtime keeps SQLite as its local durable source and synchronizes queued memory records to Supabase.

Before enabling remote sync, apply `supabase/migrations/0001_kryptoman_memory.sql` in the KRYPTOMAN Supabase SQL Editor. Then run:

```bash
python tools/check_supabase.py
```

The check is read-only and verifies connectivity plus the required table columns. The GitHub Actions check uses the repository secret `KRYPTOMAN_SUPABASE_DB_URL`.

## Install and run

```bash
python -m pip install -r requirements.txt
python -m compileall -q .
python -m pytest -q
python main.py
```

Live Telegram delivery requires the dedicated token and private chat ID. Live Supabase sync requires the dedicated database URL and the migration above. A successful offline test does not prove that either external credential is valid.

## Safety

- No automatic exchange execution.
- No private Bybit API keys or account access.
- No real credentials, local SQLite databases, runner credentials or runtime logs in Git.
- Keep the original KRYPTONITE agent and its repository unchanged.
