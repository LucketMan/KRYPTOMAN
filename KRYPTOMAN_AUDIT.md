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
- Optional blockchain autostart is disabled by default. Order book, news, derivatives, blockchain and whale context are supporting evidence, not independent signal generators.
- No private Bybit account access or exchange order execution is part of the design.

## Automated checks

The latest Codespaces apply attempt copied the tracked project files, compiled the Python sources and passed the offline regression tests. The latest live Telegram identity step also passed.

The latest Supabase checks did NOT reach the database. The configured hostname resolved to an IPv6 address, while the runner reported `Network is unreachable` on port 5432. This is a network/endpoint compatibility failure; it does not prove that the database password is wrong, and it does not verify that the migration has been applied.

## Functional gap against the previously agreed Telegram workflow

The inline `ОТКРЫЛ СДЕЛКУ` button exists and the callback is wired to MAIN. However, the current handler asks only for the actual fill price. It explicitly tells the user that amount and leverage are not requested. The current `risk.py` is intentionally a public market/setup-risk assessor and does not calculate position size, leverage, margin or account-risk percentages.

Therefore, the agreed post-confirmation amount/leverage and position-risk calculation flow is NOT implemented yet. Existing structural SL and three TPs are generated as part of the pre-entry scenario, not recalculated from user-entered size/leverage. This must be implemented and regression-tested before declaring full Telegram workflow compliance. No exchange execution is involved.

## Remaining deployment gates

1. Replace the repository secret `KRYPTOMAN_SUPABASE_DB_URL` with the KRYPTOMAN project's IPv4-compatible **Session Pooler** connection URI from Supabase Connect. Preserve the username, port and database name exactly as displayed by Supabase; URL-encode special characters in the database password.
2. Run the read-only checker again. A successful connection alone is insufficient: it must confirm both required tables and columns.
3. Apply `supabase/migrations/0001_kryptoman_memory.sql` in the dedicated KRYPTOMAN Supabase SQL Editor if the checker reports missing tables/columns.
4. Add the same dedicated Telegram and Supabase values to **Codespaces Secrets** (or a private, ignored local `.env`) before running `python main.py` interactively in the Codespace. GitHub repository Actions secrets are injected into workflow jobs; they are not automatically exported into an interactive terminal.
5. Start MAIN only after Telegram identity verification and runtime configuration checks pass. Begin with observation/testing; no automated exchange execution is enabled.

## Cleanup safety

The Codespaces apply workflow excludes Runner work directories, virtual environments, credentials, local databases and secret files. It removes only an explicit allow-list of obsolete root-level diagnostic files. Preserve Runner credentials, local databases, `.env` and other private runtime data.
