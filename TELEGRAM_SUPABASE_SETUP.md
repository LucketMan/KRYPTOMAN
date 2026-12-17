# CURRENT REPOSITORY / CODESPACES STATUS — 17 DECEMBER 2026

> This is the authoritative status snapshot for this branch. Older dated status notes below are historical records and are superseded where they conflict with this snapshot.

- Verified source HEAD before this documentation refresh: `3cdfb4c25c29b1507807fb55837b621200475ed5` on `feat/1m-impulse-forecast-entry`.
- Codespaces self-hosted sync/audit run #233 (`50115136516`) completed SUCCESS on that exact HEAD. Safe fast-forward, Python compilation, tracked-file hash/inventory audit (66 tracked files), full regression plus master MD/TXT audit, safe cache maintenance and final exact-HEAD/artifact-preservation verification passed.
- GitHub Actions focused regression #272 (`50115147899`) and Position Risk and Reversal #331 (`50115147712`) completed SUCCESS on the same source HEAD.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`; PR #54 remains OPEN, DRAFT and UNMERGED.
- Remaining release gates: historical/out-of-sample predictive performance, controlled live Telegram delivery, fresh read-only Supabase connectivity, legacy Order Book score-equivalence review and sustained 24/7 soak. CI does not prove profitability or production readiness.
- Automatic exchange execution, wallet access, position sizing, leverage selection and automatic position closing remain prohibited.

---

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

## Supabase — dedicated KRYPTOMAN project

1. Open the KRYPTOMAN Supabase project, not the legacy project's dashboard.
2. Open **Connect** and choose the **Session Pooler** connection method. Use the IPv4-compatible pooler URI shown by Supabase.
3. Copy the full PostgreSQL URI. Preserve the pooler username, host, port and database name exactly. URL-encode special characters in the database password.

   For this project, the expected Session Pooler identity is username `postgres.fzdkttmpalvmmegdzqux`, host `aws-0-eu-west-2.pooler.supabase.com`, port `5432`, database `postgres`. The URI shape is `postgresql://postgres.fzdkttmpalvmmegdzqux:<URL-ENCODED-PASSWORD>@aws-0-eu-west-2.pooler.supabase.com:5432/postgres?sslmode=require`. Do not replace the username with plain `postgres`.
4. Store it as `KRYPTOMAN_SUPABASE_DB_URL` in Codespaces Secrets (or the private local `.env`) for MAIN's runtime.
5. Also add `KRYPTOMAN_SUPABASE_DB_URL` under repository **Settings → Secrets and variables → Actions** for hosted connection checks.
6. Run `python tools/check_supabase.py`. The checker is read-only and verifies connectivity and required columns.
7. If the checker reports missing tables or columns, open the dedicated KRYPTOMAN project's **SQL Editor**, run `supabase/migrations/0001_kryptoman_memory.sql`, then rerun the checker.

### Previous Supabase verification — 15 December 2026

After the database password was reset and `KRYPTOMAN_SUPABASE_DB_URL` was updated in GitHub Actions Secrets, latest check run [49541564427](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49541564427) passed:
- PostgreSQL connection established.
- Required columns in `public.knowledge_memory` and `public.market_observations` verified.
- Read permissions verified.
- No database data was changed.

This run checked source revision `9619c7b65f675e3acc1a2f0374ea5daba7b9e4ea`, not the current main revision. A fresh read-only check against the current revision remains required and must be recorded in [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md).

MAIN keeps local SQLite memory even if Supabase is temporarily unavailable; queued records are retried when the database becomes reachable.

## Secret handling

Never paste bot tokens, database passwords, service-role keys or full connection strings into chat or Git. Do not reuse the old agent's generic `SUPABASE_DB_URL`. Keep `.env`, local SQLite files and runtime logs out of Git.

## Current verification reference

Current Codespaces synchronization, offline tests and remaining release gates are maintained in [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md). Re-run the read-only Telegram and Supabase checks above after changing credentials; historical preflight results do not prove current credentials are valid.
