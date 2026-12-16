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

Latest Codespaces apply run [49847270591](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49847270591) copied 52 tracked files from `main` commit `e7251c1293091da4a773a002512b254c1dc9d59a`, compiled core modules and passed 244 tests (10 skipped; 14 subtests). A backup was created before copying. No KRYPTOMAN process was running or started by the workflow. Before starting MAIN, perform the read-only Telegram configuration check below and a controlled delivery test. Telegram identity and private destination were verified in an earlier revision; recheck after any credential change.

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


## Latest source synchronization

On 16 December 2026, Codespaces apply run [49847270591](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49847270591) copied 52 tracked files from the merged `main` commit `e7251c1293091da4a773a002512b254c1dc9d59a`, compiled the core modules and passed 244 tests (10 skipped; 14 subtests). A backup was created before the copy. The run did not start or stop the bot. Recheck Telegram and Supabase credentials using the read-only commands above before starting MAIN.


## Latest live preflight — 16 December 2026

Codespaces finalization run [49857780889](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49857780889) confirmed Telegram bot identity and private destination (**PASS**) and Supabase PostgreSQL connectivity, required memory/market-observation columns and read permissions (**PASS**). Checks were read-only: no Telegram message was sent and no database data was changed. The same run synchronized Codespaces `main`, then compiled the source and passed 246 tests (10 skipped; 14 subtests). No KRYPTOMAN process was started. Historical signal replay and a controlled Telegram delivery test remain separate release gates.


## Current deployment boundary — 16 December 2026

The last fully documented Codespaces finalization was run 49857780889, which synchronized the workspace to commit 6a8f478a7b7e0b4152795e9bf9dca71b2a95a042 and passed read-only Telegram/Supabase preflights. That is a historical deployment record, not proof that the latest source is present.

The current repository main is cf5253a8160d206fbd8e3a2ce6024116af879e88. Codespaces apply run 49876962362 is queued. Do not start MAIN or claim that current Telegram/Supabase runtime configuration was revalidated until the current apply/finalization checks complete. No credentials or secret values are included in audit reports.


## Latest source deployment boundary — 16 December 2026

The last fully documented Codespaces finalization (run 49857780889) synchronized the workspace to commit 6a8f478a7b7e0b4152795e9bf9dca71b2a95a042 and passed read-only Telegram/Supabase preflights. That is a historical record only.

Current main is 4696fde34947c1a0f5838ebfab0247840b4f55b4. The queued apply run 49878650342 targets current main but has not yet completed. Do not start MAIN or claim current Telegram/Supabase runtime verification until the latest apply/finalization checks complete. No credentials or secret values are included in audit reports.


## Current source deployment and credential verification boundary — 16 December 2026

Current main is `e936f153f28b784f3a2c2bcc18666c7188aa485c`. Latest regression run `49882198197` passed (267 tests, 10 skipped). The self-hosted Bybit validation passed on prior runtime revision `4696fde`; the latest diagnostics-only change still requires a new validation after Codespaces apply. Apply run `49882198270` is queued. Do not claim current Telegram/Supabase credentials or runtime connectivity have been revalidated on the latest revision.

After the apply and full audit complete, repeat only the read-only Telegram identity/configuration and Supabase connectivity/schema checks. Do not print secret values, send test messages, modify database records, or start MAIN as part of synchronization. Historical Telegram/Bybit event replay and a controlled delivery test remain separate release gates.


## Authoritative current status — 16 December 2026

- Current repository main at the start of this audit update: `e936f153f28b784f3a2c2bcc18666c7188aa485c`. This is the exact source baseline for the pending Codespaces apply.
- Regression run `49882198197` on this main revision completed successfully. Additional regression run `49882704231` also passed on a later candidate revision; run `49882992146` completed successfully. Do not mix these test results with the live workspace status.
- Codespaces apply run `49882198270` targets current main and is queued. No final apply manifest, live Git HEAD, complete source hash comparison, full MD/TXT inventory, post-sync compile/test report or clean tracked Git status has yet been confirmed for this exact revision.
- Last successful self-hosted three-cycle Bybit dry run `49876774398` tested runtime revision `4696fde34947c1a0f5838ebfab0247840b4f55b4`: 30 reports, 2 final approvals, 28 rejected/NO TRADE, 0 invariant violations. Telegram delivery, persistence, background workers and exchange order execution were disabled. This validates pipeline invariants for that sample only, not profitability or current-main behavior.
- Hosted Bybit validation `49882198035` is in progress; no result is claimed until it finishes and its artifact is reviewed. The earlier hosted run `49878450737` failed before symbol analysis with HTTP 403.
- The full audit must inventory and compare user-owned files, including logs and data, without printing secret contents or deleting user data. Only runner internals, credentials and generated caches may be excluded from appropriate reports; no unknown files may be removed.
- Historical QQQUSDT SHORT replay, predictive performance, live Telegram delivery test and 24/7 soak remain NOT VERIFIED. Production certification is withheld.



## Latest repository and Codespaces audit status — 16 December 2026

Current repository baseline before this documentation correction: `de598570428eab2081dca729bf55be7e604925f1`.

- Main regression run `49882198197`: PASS — compile and undefined-name checks passed; 267 tests passed, 10 skipped. Follow-up PR regression runs `49882704231` and `49882992146` also completed successfully; 267 tests passed, 10 skipped.
- The completed self-hosted Bybit validation `49876774398` actually ran on Codespaces runtime revision `4696fde34947c1a0f5838ebfab0247840b4f55b4` (confirmed by the job log's VALIDATION_HEAD), not `daca42f`. It produced 30 reports across 3 cycles, 2 final approvals (SOXLUSDT LONG and SOXSUSDT SHORT), 28 rejected/NO TRADE and 0 invariant violations. Telegram delivery and exchange orders were disabled. This is a pipeline sample, not a profitability test.
- Current Codespaces apply run `49883657468` is queued for repository revision `de598570...`. No final apply manifest, live Git HEAD, exact file-hash comparison, full workspace inventory, post-sync compile/test result or final clean tracked Git status is yet confirmed for this revision.
- Self-hosted market validation run `49878242401` is still in progress. Its event SHA is older; do not treat it as current-main evidence until its log's actual VALIDATION_HEAD and final artifact are inspected.
- Hosted Bybit run `49882198035` failed before symbol analysis: all three cycles received HTTP 403 from the public dynamic-universe request, produced zero reports and used no fixed-symbol fallback. This is an external access failure, not a signal-quality result.
- The repository contains 55 tracked files, 9 Markdown documents and 1 master-spec TXT. The tracked tree has no zero-byte files or identical Git blobs. The master Markdown/TXT pre-check finds all 14 numbered sections (including 6.1), all headings and required trading anchors in both copies. Full live-Codespaces hash and document checks remain pending.
- PR #43 added exact-SHA Codespaces apply, safe Git HEAD/index alignment after backup, stale-snapshot protection, full inventory/hash checks, master MD/TXT parity and post-apply market validation. The full-audit workflow's redundant malformed shell echo is corrected in this update.
- Preserve databases, logs, `1.txt`, news archive, credentials, Runner internals, backups and unknown/untracked user files. Only generated caches and individually confirmed obsolete bootstrap artifacts may be removed after identity checks. No unnecessary tracked source file has been identified for deletion.
- The QQQUSDT SHORT incident is confirmed in `1 (8).txt`: the signal was approved and delivered; Entry 631.33, SL 631.90, TP1 628.82, TP2 626.97, TP3 624.57, reported R/R 1.6024; a bullish-against-SHORT account-ratio warning (1.58398) and weak-volume warning were present; a later SL_HIT was logged at Mark 632.51. The complete user-fill/post-entry chronology is not established, so this single loss does not justify silently changing the derivatives threshold.
- Historical QQQUSDT causal replay, out-of-sample predictive performance, live Telegram delivery retest and 24/7 soak remain NOT VERIFIED. Production certification remains withheld.

