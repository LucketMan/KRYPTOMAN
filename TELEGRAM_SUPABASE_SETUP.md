# KRYPTOMAN Telegram and Supabase setup

## Telegram — @KRYPTOMAN_AI_bot

The bot must use its own token. Never reuse the token from the legacy agent.

For running `python main.py` directly inside the Codespace, provide these values through **Codespaces Secrets** (then restart/rebuild the Codespace so the environment receives them) or a private local `.env` file in `/workspaces/KRYPTOMAN`:

- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`: token created for @KRYPTOMAN_AI_bot.
- `KRYPTOMAN_TELEGRAM_CHAT_ID`: positive numeric private chat ID for the owner.
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS`: optional comma-separated owner user IDs.
- `KRYPTOMAN_TELEGRAM_POLLING=true`.

To let GitHub Actions verify the bot during the Codespaces apply workflow, also add the token and chat ID under repository **Settings → Secrets and variables → Actions**, using the same secret names. GitHub repository Actions secrets are injected into workflow jobs; they do not automatically appear in an interactive Codespace terminal. The workflow never prints secret values.

The latest live Actions identity check passed: the configured token belongs to @KRYPTOMAN_AI_bot and the configured destination is a private chat with the expected chat and bot IDs. This verifies identity/destination, not a user-visible test message.

## Supabase — dedicated KRYPTOMAN project

1. Open the KRYPTOMAN Supabase project, not the legacy project's dashboard.
2. Open **Connect** and choose the **Session Pooler** connection method. Use the IPv4-compatible pooler URI shown by Supabase; do not use an IPv6-only direct database hostname for this deployment.
3. Copy the full PostgreSQL URI shown by Supabase. Preserve its pooler username, host, port and database name exactly. URL-encode special characters in the database password.
4. Store it as `KRYPTOMAN_SUPABASE_DB_URL` in Codespaces Secrets (or the private local `.env`) for MAIN's runtime.
5. Also add `KRYPTOMAN_SUPABASE_DB_URL` under repository **Settings → Secrets and variables → Actions** for the hosted connection check and Codespaces apply workflow.
6. Run `python tools/check_supabase.py`. The checker is read-only and verifies connectivity and required columns.
7. If the checker reports missing tables or columns, open the dedicated KRYPTOMAN project's **SQL Editor** and run `supabase/migrations/0001_kryptoman_memory.sql`, then rerun the checker.

The latest retry reached the Session Pooler over IPv4, but PostgreSQL rejected authentication for effective user `postgres`. Re-copy the Session Pooler URI and compare its username exactly with the project-specific username displayed by Supabase; verify the database password and URL-encode any special characters. The schema has not yet been checked.

MAIN keeps local SQLite memory even if Supabase is temporarily unavailable; queued records are retried when the database becomes reachable.

## Secret handling

Never paste bot tokens, database passwords, service-role keys or full connection strings into chat or Git. Do not reuse the old agent's generic `SUPABASE_DB_URL`. Keep `.env`, local SQLite files and runtime logs out of Git.
