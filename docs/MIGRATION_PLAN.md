# KRYPTOMAN migration plan

## Source audit completed

- Inspected the uploaded KRYPTONITE archive: 109 ZIP entries.
- Identified 15 runtime Python modules and the inherited regression suite.
- Audited Telegram environment configuration, memory/Supabase connection expectations, entry point and documented trading constraints.
- Excluded local SQLite databases, runtime state, caches, bytecode, provenance/hash manifests and credentials from the migrated package.
- Built a sanitized KRYPTOMAN source archive and ran the inherited tests locally.

## Verified source behavior

- Bybit USDT linear perpetual market analysis using public market data.
- Eight timeframes and five independent technical evidence families; the source documents a 4-of-5 gate and additional timeframe/structure confirmations.
- Entry, SL and TP1-TP3 scenario calculation with net reward/risk checks.
- Telegram durable delivery queue, retry/recovery, allow-listed command handling and manual position confirmation using the actual fill price.
- Local-first SQLite memory with optional Supabase PostgreSQL synchronization.
- The inherited project does not place, amend or close exchange orders.

## Verification so far

- Python compilation: passed.
- Inherited pytest suite: 204 passed.
- Telegram live token validation/delivery: not tested.
- Supabase live connectivity/sync: not tested.
- Persistent deployment: not performed.

## Current repository handoff

- Repository: `LucketMan/KRYPTOMAN`.
- Import branch: `port/kryptoman-full-source`.
- A safe archive-import script and workflow are committed to that branch.
- The sanitized source archive must be uploaded to the branch root as `KRYPTOMAN_SOURCE.zip`; the workflow will unpack only allowed source/config/documentation files, discard the archive and commit the imported project.
- The `main` branch is not changed by this import workflow.

## Credentials and safety

- Store the new bot token only as `TELEGRAM_BOT_TOKEN` in GitHub Actions/deployment secrets.
- Set `TELEGRAM_CHAT_ID` and `TELEGRAM_ALLOWED_USER_IDS` as private deployment secrets.
- Set `SUPABASE_DB_URL` only in the server-side runtime environment.
- Never commit tokens, database passwords, API keys, runtime databases or state files.
- Keep the original KRYPTONITE repository, database, bot and deployment untouched.
