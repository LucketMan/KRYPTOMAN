# KRYPTOMAN Telegram and Supabase setup

## Telegram — @KRYPTOMAN_AI_bot

In Codespaces, add these secrets/environment variables:

- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`: token created for @KRYPTOMAN_AI_bot.
- `KRYPTOMAN_TELEGRAM_CHAT_ID`: positive numeric private chat ID for the owner.
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS`: optional comma-separated owner user IDs.
- `KRYPTOMAN_TELEGRAM_POLLING=true`.

Do not send the token in ChatGPT or commit it. The module refuses group/channel chat IDs. Start the bot only after both token and private chat ID are set. MAIN sends a startup delivery-path check; verify that it arrives in the intended private chat before relying on alerts.

## Supabase — dedicated KRYPTOMAN project

1. Open the KRYPTOMAN Supabase project, not the legacy project's dashboard.
2. Open SQL Editor and run `supabase/migrations/0001_kryptoman_memory.sql`.
3. Store the PostgreSQL connection URI as `KRYPTOMAN_SUPABASE_DB_URL` in Codespaces Secrets. Use the database password for the KRYPTOMAN project; URL-encode special characters in the password.
4. Run `python tools/check_supabase.py`. It performs a read-only connectivity and schema check.
5. MAIN keeps local SQLite memory even if Supabase is temporarily unavailable; queued records are retried when the database becomes reachable.

Never paste database passwords, service-role keys or full connection strings into chat or Git.
