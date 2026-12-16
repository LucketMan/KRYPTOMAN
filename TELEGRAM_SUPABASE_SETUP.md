# KRYPTOMAN Telegram and Supabase setup

## Telegram — @KRYPTOMAN_AI_bot

Use only the dedicated token for @KRYPTOMAN_AI_bot. Never reuse the legacy agent's token.

For running `python main.py` directly inside Codespaces, provide these values through **Codespaces Secrets** (then restart/rebuild the Codespace so the environment receives them) or a private local `.env` file in `/workspaces/KRYPTOMAN`:

- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`
- `KRYPTOMAN_TELEGRAM_CHAT_ID`
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS` (optional)
- `KRYPTOMAN_TELEGRAM_POLLING=true`

To let GitHub Actions verify the bot during the Codespaces apply workflow, also add the token and chat ID under repository **Settings → Secrets and variables → Actions**, using the same secret names. Repository Actions secrets do not automatically appear in an interactive Codespace terminal. Workflows must never print secret values.

Before starting MAIN, run this safe configuration check from the project root:

```bash
python tools/check_telegram_config.py
```

For a read-only live check of the token identity and private destination (Telegram getMe/getChat; no message is sent):

```bash
python tools/check_telegram_config.py --live
```

The check reports only whether values are present; it never prints the token or chat ID. The local `.env` must be beside `main.py` at `/workspaces/KRYPTOMAN/.env`. If using Codespaces Secrets, restart/rebuild the Codespace after changing them so the terminal receives the new environment.

The signal workflow is two-step:
1. The setup card offers **ОТСЛЕЖИВАТЬ СИГНАЛ**.
2. Pressing it reveals **ОТКРЫЛ СДЕЛКУ** on that card.
3. Only after a real manual exchange entry, press the second button and enter the actual fill price.
4. MAIN then creates a unique position ID and starts monitoring. It does not ask for amount/leverage or place/modify/close orders.

A signal, price touch or entry-condition alert is not proof of an open position. Only one user-confirmed OPEN position per symbol is allowed. After actual fill confirmation, the symbol is excluded from new LONG/SHORT entry signals until the position is confirmed closed. Position-risk alerts continue; stopping monitoring does not close the exchange position and does not unlock new entry signals.

The latest Codespaces apply run `49541564460` passed; Telegram identity and configured private destination were verified for @KRYPTOMAN_AI_bot. Re-run the check after changing credentials.

## Supabase — dedicated KRYPTOMAN project

1. Open the KRYPTOMAN Supabase project, not the legacy project's dashboard.
2. Open **Connect** and choose the **Session Pooler** connection method. Use the IPv4-compatible pooler URI shown by Supabase.
3. Copy the full PostgreSQL URI. Preserve the pooler username, host, port and database name exactly. URL-encode special characters in the database password.

   For this project, the expected Session Pooler identity is username `postgres.fzdkttmpalvmmegdzqux`, host `aws-0-eu-west-2.pooler.supabase.com`, port `5432`, database `postgres`. The URI shape is `postgresql://postgres.fzdkttmpalvmmegdzqux:<URL-ENCODED-PASSWORD>@aws-0-eu-west-2.pooler.supabase.com:5432/postgres?sslmode=require`. Do not replace the username with plain `postgres`.
4. Store it as `KRYPTOMAN_SUPABASE_DB_URL` in Codespaces Secrets (or the private local `.env`) for MAIN's runtime.
5. Also add `KRYPTOMAN_SUPABASE_DB_URL` under repository **Settings → Secrets and variables → Actions** for hosted connection checks.
6. Run `python tools/check_supabase.py`. The checker is read-only and verifies connectivity and required columns.
7. If the checker reports missing tables or columns, open the dedicated KRYPTOMAN project's **SQL Editor**, run `supabase/migrations/0001_kryptoman_memory.sql`, then rerun the checker.

### Current verification — 15 December 2026

After the database password was reset and `KRYPTOMAN_SUPABASE_DB_URL` was updated in GitHub Actions Secrets, latest check run [49541564427](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49541564427) passed:
- PostgreSQL connection established.
- Required columns in `public.knowledge_memory` and `public.market_observations` verified.
- Read permissions verified.
- No database data was changed.

This run checked source revision `9619c7b65f675e3acc1a2f0374ea5daba7b9e4ea`. A repeat check against the latest branch revision is tracked in [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md).

MAIN keeps local SQLite memory even if Supabase is temporarily unavailable; queued records are retried when the database becomes reachable.

## Secret handling

Never paste bot tokens, database passwords, service-role keys or full connection strings into chat or Git. Do not reuse the old agent's generic `SUPABASE_DB_URL`. Keep `.env`, local SQLite files and runtime logs out of Git.

## Source revision and Codespaces synchronization

The branch `fix/prevalidation-opposite-1m-v2` is based on the latest `fix/position-risk-reversal` source and adds pre-validation opposite-1m rejection logic. A GitHub branch update does not modify an already-running Codespace. Confirm the branch/commit in `/workspaces/KRYPTOMAN`, pull the reviewed revision, restart the bot, and verify Telegram events before treating the fix as active.
The pre-validation opposite-1m veto revision `fix/prevalidation-opposite-1m-v2` passed GitHub Actions run `49780750047` (249 tests passed, 10 skipped; Python compilation passed). This does not update an already-running Codespace: pull the reviewed commit and restart MAIN before live verification.
The latest reversal/entry-safety regression run `49782430172` passed: 252 tests passed, 10 skipped; Python compilation passed. Active opposite 1m events now cancel stale unentered cards and send a Telegram cancellation notice. Pull the reviewed source branch and restart MAIN before live verification; the existing Codespace does not update automatically.
The exact Codespaces snapshot repair was merged by PR #11 into `port/kryptoman-full-source` at `2a5d1560`, based on snapshot commit `e494c942`. Its regression workflow `49782939983` passed (252 tests passed, 10 skipped; compilation passed). Pull `origin/port/kryptoman-full-source` inside `/workspaces/KRYPTOMAN`, then restart MAIN; the existing process does not update automatically.
## Latest Actions status — 16 December 2026

Trading regression on `port/kryptoman-full-source` passed in run `49783858722` (252 tests passed, 10 skipped; compilation passed). The separate Supabase workflow `49783858756` failed before connecting because `KRYPTOMAN_SUPABASE_DB_URL` was not set in the Actions environment. Confirm that this exact secret name exists under repository Settings → Secrets and variables → Actions; do not paste its value into chat or Git.