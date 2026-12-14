# KRYPTOMAN source audit — 14 December 2026

## Source reviewed

The Codespaces snapshot was reviewed from the `kryptoman/adaptation` branch. Runtime files include MAIN, Telegram, memory, news, order book, risk, data validation, decisions, models, Fibonacci, microstructure, blockchain and whale tracking, plus regression tests and dependency metadata.

## Confirmed integration findings and changes

- MAIN identifies itself as KRYPTOMAN AI and scans up to 10 Bybit USDT linear contracts over eight configured timeframes.
- Telegram has durable delivery, private-chat validation, command authorization and inline callback handlers. The runtime now accepts only dedicated `KRYPTOMAN_TELEGRAM_*` variables. Generic `TELEGRAM_*` fallbacks were removed to prevent accidental delivery through credentials belonging to the legacy bot.
- MAIN's dynamic Telegram component alias and NEWS worker label were renamed to KRYPTOMAN-specific identifiers.
- Memory stores locally in SQLite and synchronizes to the PostgreSQL tables `public.knowledge_memory` and `public.market_observations`.
- The Supabase runtime and checker now accept only `KRYPTOMAN_SUPABASE_DB_URL`; generic `SUPABASE_DB_URL` fallback was removed to prevent accidental connection to the legacy database.
- A dedicated Supabase SQL migration was added with the exact columns expected by the memory sync code, fingerprint indexes and row-level security enabled.
- README, migration instructions, signal policy and compliance documentation were rewritten for KRYPTOMAN.

## Important deployment gates

The source snapshot does not contain live Telegram credentials or the private chat ID. Therefore, a successful Telegram delivery to the intended owner cannot be claimed yet.

The Supabase database schema and live connection cannot be certified from source code alone. Apply the migration in the KRYPTOMAN Supabase SQL Editor and run `python tools/check_supabase.py` with `KRYPTOMAN_SUPABASE_DB_URL` configured.

## Cleanup and validation

The Codespaces apply workflow excludes Runner work directories, virtual environments, credentials, local databases and secret files. It also removes a short allow-list of obsolete diagnostic/audit files from the Codespace after copying the tracked KRYPTOMAN source. Runner credentials, local databases, `.env` files and other private runtime data must remain outside Git and must not be deleted as part of source cleanup.

An offline CI workflow now compiles Python files and runs pytest on the adaptation branch: 198 passed and 10 optional Blockchain 26.9 contract tests were skipped in the last fully completed run. The Codespaces apply workflow copied 49 tracked project files into `/workspaces/KRYPTOMAN`; compilation and the offline regression suite passed there. The workflow explicitly reported that Telegram token/chat ID and the dedicated Supabase URL are not configured in the Codespace environment, so live Telegram and Supabase checks remain unverified. Do not start MAIN until those are configured and the Telegram identity check succeeds.
