# KRYPTOMAN Telegram and Supabase setup

## Telegram — @KRYPTOMAN_AI_bot

The bot must use its own token. Never reuse the token from the legacy agent.

For running `python main.py` directly inside the Codespace, provide these values through Codespaces Secrets (then restart/rebuild the Codespace so the environment receives them) or a private local `.env` file in `/workspaces/KRYPTOMAN`:

- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`: token created for @KRYPTOMAN_AI_bot.
- `KRYPTOMAN_TELEGRAM_CHAT_ID`: positive numeric private chat ID for the owner.
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS`: optional comma-separated owner user IDs.
- `KRYPTOMAN_TELEGRAM_POLLING=true`.

To let GitHub Actions verify the bot during the Codespaces apply workflow, also add the token and chat ID under the repository's **Settings → Secrets and variables → Actions → New repository secret**, using the same names. The workflow can also read the four dedicated values from the Codespace's private local `.env` file. It never prints their values. Do not put secrets in a tracked file or paste them into ChatGPT.

To discover the numeric private chat ID: open @KRYPTOMAN_AI_bot, press Start, send /start, then run `python tools/discover_telegram_chat.py`. The script first verifies that the token belongs to @KRYPTOMAN_AI_bot and lists private chat IDs only. Put your own ID into `KRYPTOMAN_TELEGRAM_CHAT_ID`. The module refuses group/channel IDs. MAIN verifies both the bot username and private destination before it starts scanning.

## Supabase — dedicated KRYPTOMAN project

1. Open the KRYPTOMAN Supabase project, not the legacy project's dashboard.
2. Open SQL Editor and run `supabase/migrations/0001_kryptoman_memory.sql`.
3. Store the PostgreSQL connection URI as `KRYPTOMAN_SUPABASE_DB_URL` in Codespaces Secrets (or the private local `.env`) for MAIN's runtime.
4. For the hosted Supabase connection check, add `KRYPTOMAN_SUPABASE_DB_URL` under **repository Settings → Secrets and variables → Actions → New repository secret**. Use the database password for the KRYPTOMAN project; URL-encode special characters in the password.
5. Run `python tools/check_supabase.py` in the Codespace. The apply workflow also runs this check when the dedicated URL is available.

The check is read-only and verifies connectivity plus the required table columns. MAIN keeps local SQLite memory even if Supabase is temporarily unavailable; queued records are retried when the database becomes reachable. However, the live Supabase connection and schema have not yet been verified in this deployment because no dedicated URL was available to the latest workflow.

Never paste database passwords, service-role keys or full connection strings into chat or Git. Do not reuse the old agent's generic `SUPABASE_DB_URL`.
