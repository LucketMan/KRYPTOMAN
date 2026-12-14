# KRYPTOMAN source audit — 14 December 2026

## Source reviewed

The Codespaces snapshot was reviewed from the `kryptoman/adaptation` branch. Runtime files include MAIN, Telegram, memory, news, order book, risk, data validation, decisions, models, Fibonacci, microstructure, blockchain and whale tracking, plus regression tests and dependency metadata.

## Confirmed integration findings and changes

- MAIN identifies itself as KRYPTOMAN AI and scans up to 10 Bybit USDT linear contracts over eight configured timeframes.
- Telegram has durable delivery, private-chat validation, command authorization and inline callback handlers. It previously read only generic `TELEGRAM_*` environment names. It now prioritizes dedicated `KRYPTOMAN_TELEGRAM_*` variables while retaining compatibility with the generic names.
- MAIN's dynamic Telegram component alias and NEWS worker label were renamed to KRYPTOMAN-specific identifiers.
- Memory stores locally in SQLite and synchronizes to the PostgreSQL tables `public.knowledge_memory` and `public.market_observations`.
- The Supabase Actions workflow previously passed `SUPABASE_DB_URL`, while the checker and runtime require `KRYPTOMAN_SUPABASE_DB_URL`. The workflow was corrected.
- A dedicated Supabase SQL migration was added with the exact columns expected by the memory sync code, fingerprint indexes and row-level security enabled.
- README, migration instructions, signal policy and compliance documentation were rewritten for KRYPTOMAN.

## Important deployment gates

The source snapshot does not contain live Telegram credentials or the private chat ID. Therefore, a successful Telegram delivery to the intended owner cannot be claimed yet.

The Supabase database schema and live connection cannot be certified from source code alone. Apply the migration in the KRYPTOMAN Supabase SQL Editor and run `python tools/check_supabase.py` with `KRYPTOMAN_SUPABASE_DB_URL` configured.

## Cleanup and validation

The snapshot included recursive GitHub Runner work directories and stale KRYPTONITE audit/manifests. These are not application source and are being removed from the adaptation branch. Runner credentials, local databases, `.env` files and other private runtime data must remain outside Git and must not be deleted as part of source cleanup.

An offline CI workflow now compiles Python files and runs pytest on the adaptation branch. Its actual Actions result must be checked before MAIN is started.
