# KRYPTOMAN source audit — 14 December 2026

## Source reviewed

Reviewed the tracked source tree on `kryptoman/adaptation`: MAIN, Telegram, memory, news, order book, risk, data validation, decisions, models, Fibonacci, microstructure, blockchain, whale tracking, Supabase migration, workflows and regression tests.

## Verified implementation

- MAIN loads the local KRYPTOMAN components by explicit file path and checks their required APIs before scanning.
- MAIN is configured for up to 10 Bybit USDT linear contracts and eight timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d.
- The 1m frame is timing/early-warning only; 1d is context-only. The unified scenario and independent-family confirmation gates are covered by regression tests.
- Telegram accepts only dedicated `KRYPTOMAN_TELEGRAM_*` environment variables and verifies the configured bot identity and private destination before startup.
- The live GitHub Actions identity check now PASSES: bot username `KRYPTOMAN_AI_bot`, private chat type, chat ID and bot ID were verified. Secret values were masked and not exposed in logs.
- Memory uses local SQLite as its durable source and synchronizes queued records to `public.knowledge_memory` and `public.market_observations`. The migration defines the columns used by the remote insert/update statements.
- Supabase uses only `KRYPTOMAN_SUPABASE_DB_URL`; there is no generic or legacy database URL fallback.
- Optional blockchain autostart is disabled by default. Order Book is now disabled in MAIN by user choice; no Order Book WebSocket is started and no book data is consumed. News, derivatives, blockchain and whale context remain supporting context.
- No private Bybit account access or exchange order execution is part of the design.

## Order Book configuration

The active MAIN scan no longer starts the Order Book WebSocket engine. It supplies an explicitly unavailable/disabled report to downstream decision code, so Order Book cannot affect signal direction, quality gates or monitoring. The module remains in the repository only for isolated tests/maintenance; it is not separately installed or run.

## Automated checks

The latest Codespaces apply attempt copied the tracked project files, compiled the Python sources and passed the offline regression tests. The latest live Telegram identity step also passed.

The latest Supabase retry reached the Session Pooler over IPv4 (`18.135.253.94:5432`), so the IPv4 routing issue is resolved. PostgreSQL then rejected authentication with `password authentication failed for user "postgres"`. This proves the configured URI reached the database endpoint, but its effective username/password combination was rejected. The schema was not inspected and the migration is not yet verified. The error identifies the effective username as `postgres`; compare the URI username character-for-character with the Session Pooler username displayed by Supabase (the project-specific pooler username may include the project reference).

## Agreed manual position-confirmation workflow

The current Telegram behavior is correct and matches the user's requirement: the user opens and manages the trade manually, chooses their own position size and leverage, then presses `ОТКРЫЛ СДЕЛКУ`. The bot asks only for the actual fill price. After that price is confirmed, MAIN registers the position and starts monitoring the scenario. The bot does not ask for amount, leverage, margin or contract quantity, and it does not place, modify or close exchange orders.

## Remaining deployment gates

1. Correct the repository secret `KRYPTOMAN_SUPABASE_DB_URL`: the current attempt reaches IPv4 Session Pooler but authentication fails for effective user `postgres`. Copy the complete Session Pooler URI again and preserve its exact project-specific username, host, port and database name; URL-encode special characters in the database password.
2. Run the read-only checker again. A successful connection alone is insufficient: it must confirm both required tables and columns.
3. Apply `supabase/migrations/0001_kryptoman_memory.sql` in the dedicated KRYPTOMAN Supabase SQL Editor if the checker reports missing tables/columns.
4. Add the same dedicated Telegram and Supabase values to **Codespaces Secrets** (or a private, ignored local `.env`) before running `python main.py` interactively in the Codespace. GitHub repository Actions secrets are injected into workflow jobs; they are not automatically exported into an interactive terminal.
5. Start MAIN only after Telegram identity verification and runtime configuration checks pass. Begin with observation/testing; no automated exchange execution is enabled.

## Cleanup safety

The Codespaces apply workflow excludes Runner work directories, virtual environments, credentials, local databases and secret files. It removes only an explicit allow-list of obsolete root-level diagnostic files. Preserve Runner credentials, local databases, `.env` and other private runtime data.
