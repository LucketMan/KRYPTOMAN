# KRYPTOMAN Telegram and Supabase setup

## Telegram — @KRYPTOMAN_AI_bot

In Codespaces, add these secrets/environment variables:

- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`: token created for @KRYPTOMAN_AI_bot.
- `KRYPTOMAN_TELEGRAM_CHAT_ID`: positive numeric private chat ID for the owner.
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS`: optional comma-separated owner user IDs.
- `KRYPTOMAN_TELEGRAM_POLLING=true`.

Do not send the token in ChatGPT or commit it. To discover the numeric private chat ID: open @KRYPTOMAN_AI_bot, press Start, send /start, then run `python tools/discover_telegram_chat.py`. The script first verifies that the token belongs to @KRYPTOMAN_AI_bot and lists private chat IDs only. Put your own ID into `KRYPTOMAN_TELEGRAM_CHAT_ID`. The module refuses group/channel IDs. MAIN verifies both the bot username and private destination before it starts scanning.

## Supabase — dedicated KRYPTOMAN project

1. Open the KRYPTOMAN Supabase project, not the legacy project's dashboard.
2. Open SQL Editor and run `supabase/migrations/0001_kryptoman_memory.sql`.
3. Store the PostgreSQL connection URI as `KRYPTOMAN_SUPABASE_DB_URL` in Codespaces Secrets (and as a GitHub Actions secret with the same name if you want the hosted check). Use the database password for the KRYPTOMAN project; URL-encode special characters in the password. Do not reuse the old agent's generic `SUPABASE_DB_URL`.
4. Run `python tools/check_supabase.py`. It performs a read-only connectivity and schema check.
5. MAIN keeps local SQLite memory even if Supabase is temporarily unavailable; queued records are retried when the database becomes reachable.

Never paste database passwords, service-role keys or full connection strings into chat or Git.
