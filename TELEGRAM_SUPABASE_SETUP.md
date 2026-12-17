> **CURRENT SOURCE AUDIT — 17 DECEMBER 2026**
> Repository `LucketMan/KRYPTOMAN`; branch `fix/scalping-rules-final-alignment`; PR #55 is open/draft and unmerged. Source baseline `7568d0c9fb730e3a2399eedafe1708917ad91c5b` has successful GitHub focused regression and position-risk/reversal workflows on that exact SHA. This documentation/workflow update is a new revision and requires its own CI plus self-hosted Codespace exact-HEAD sync, full test run, import and MD/TXT audit before declaring complete or advising bot launch. The Codespace hash for this revision is not yet verified. Live Telegram/Bybit replay, out-of-sample signal quality, Order Book equivalence, fresh read-only Supabase/restart validation and sustained 24/7 soak remain release gates. No profitability or production-readiness claim.
> **Controlling trading rules:** `MASTER_TRADING_SPEC.md` and `.txt`. Older dated branch/HEAD/test/status blocks in this document are historical and superseded by this current audit note and the master spec. Normative policy: 5m direction + two closed candles; valid 15m must agree; 30m neutral allowed, strong confirmed opposing structure blocks; 1h risk context only with enhanced countertrend checks; 2h/4h context without automatic veto; 1m forecast → prepared zone → zone touch → later closed-candle pullback → existing MTF/family/structure/risk gates. Missing/invalid data never confirms. Structural Entry/SL/TP; Net TP2 R/R >=1.50 after costs; 4/5 families on both 5m and 15m; manual execution only; no exchange trading API, automatic order/position control, sizing or leverage. Telegram only approved zone/confirmed/cancel statuses, no raw 1m or NO TRADE spam.

> **CURRENT POLICY AUDIT — 17 DECEMBER 2026**
> Repository `LucketMan/KRYPTOMAN`; branch `fix/scalping-rules-final-alignment`; PR #55 is unmerged. This policy audit aligns the current documentation with the user's scalping rules. The updated commit requires exact-HEAD CI and Codespaces verification; it is not yet certified live-synced, production-ready, or profitable.
> **Normative rules:** 5m sets short-term direction on closed candles; two consecutive closed 5m candles confirm. 15m must be valid and agree; neutral/missing/opposite blocks. 30m structural control: neutral allowed, strong confirmed opposing BOS/CHoCH/MSS requires wait/cancel. 1h risk context, not a directional veto; opposing 1h permits countertrend only with 4/5 families on each primary frame, enhanced 5m/15m structure, confirmed 1m impulse/pullback, clear space to opposing zone, and TP2 Net R/R >=1.50 after costs. 2h/4h context only, no automatic veto. 1m forecasts counter-impulse, prepares zone/invalidation, then waits for zone touch and a later closed-candle pullback; never votes direction or emits final signal alone. Invalid/missing data is never confirmation. No thresholds weakened.
> Structural Entry/SL/TP1/2/3; 0.30%/0.50%/1.00% are guides only when structure allows; no artificial TP. Telegram statuses only: PREPARED ENTRY ZONE, one-time ENTRY ZONE APPROACHING, LONG CONFIRMED, SHORT CONFIRMED, and CANCELLED for a previously sent zone. No NO TRADE, raw 1m alerts, developing reversals, weak/conflicting signals or duplicates. Manual execution only; no exchange orders, wallet access, automated sizing/leverage, or automatic closing. Older status blocks are historical, not current verification.

---

АКТУАЛЬНОЕ ПРАВИЛО ДОКУМЕНТАЦИИ — 17.12.2026


> **HISTORICAL REPOSITORY STATUS — SUPERSEDED BY AUDIT UPDATE — 17 DECEMBER 2026 (PR #55, NOT YET MERGED OR VERIFIED IN CODESPACES)**
> Current review branch: `fix/scalping-rules-final-alignment`; policy/code baseline `38531b6addd5ff4ac444c43d0de017c735605ae7`. It includes current `main` at `f516c9c62ead8dae5ba22257a661780a06594075` (0 commits behind). PR #55 is open/draft. This revision aligns the 1h countertrend policy with the master requirement: keep 4/5 families on each closed 5m and 15m frame, require strengthened structure/impulse-pullback/room/Net R/R checks, and do not add a 5/5 gate. No CI run is recorded for the exact policy SHA; Codespaces exact-HEAD sync, full regression, MD/TXT audit and import check remain unverified. Historical snapshots below are archival, not proof for this revision. Release gates remain open: historical/out-of-sample signal quality, controlled Telegram delivery, current read-only Supabase/restart check, Order Book equivalence review and sustained 24/7 soak. Do not claim production readiness or profitability.
Контролирующая спецификация — MASTER_TRADING_SPEC.md/.txt. Исторические статусные записи в сохранённом ниже тексте являются архивом и не описывают текущее состояние. Текущий код/тест/синхронизация подтверждаются только последним успешным workflow для точного HEAD.

# HISTORICAL VERIFIED BASELINE — NOT CURRENT HEAD — 17 DECEMBER 2026

- Repository: `LucketMan/KRYPTOMAN`; active branch: `feat/1m-impulse-forecast-entry`.
- Verified baseline before this documentation-only refresh: `32dbd77b1cd5ce419c05f0163e8376e236fa743c`.
- Codespaces sync/audit run `50115691571`: SUCCESS; live Codespaces branch and HEAD matched this commit exactly.
- Codespaces audit: 66 tracked files, missing 0, different 0; 13 tracked MD/TXT documents inventoried. Existing untracked runtime files, `temporary operator log`, `artifacts/`, logs, SQLite/state files, Runner files and secrets were preserved.
- Live Codespaces checks: Python 3.14.2; compileall PASS; pytest 308 passed, 10 skipped, 14 subtests passed; master MD/TXT section/anchor audit PASS; `import main` PASS; tracked worktree clean.
- GitHub Actions on this baseline: focused regression run ID `50115702131` SUCCESS; position-risk regression run ID `50115702024` SUCCESS.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. PR #55 is OPEN, DRAFT and UNMERGED.
- Remaining release gates: out-of-sample predictive-quality evaluation, controlled Telegram delivery, fresh read-only Supabase verification, Order Book legacy-score equivalence review and sustained 24/7 soak. Passing tests and synchronization do not prove profitability or production readiness.
- No automatic exchange orders, wallet access, automatic sizing/leverage, or automatic position closing.
- Normative rule: `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt` are the sole controlling trading specification. Other documents may describe implementation, operations, tests or historical evidence, but must not add, weaken or contradict trading requirements. Older dated status snapshots below are historical and superseded.
- This is the verified baseline immediately before this documentation-only refresh. The new documentation commit must be re-synchronized and re-audited before its own HEAD is called verified.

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


## Current scalping/Fibonacci policy amendment — 17 December 2026
The governing requirements are the current MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt plus SIGNAL_ACCURACY_UPGRADE_SPEC.md/.txt. The existing deterministic 1m forecast lifecycle remains the single implementation. Fibonacci retracement 0.382/0.500/0.618/0.786 is now optional confluence refinement against an already selected confirmed structure/liquidity target (maximum separation 0.30 ATR); it never creates direction or target independently. Forecast records levels and confluence usage. Missing/ambiguous swings leave the structural forecast unchanged. No zone touch alone confirms a trade; closed-candle pullback and mandatory MTF/risk gates remain. New branch: feat/fibonacci-entry-forecast-upgrade. This change is under regression and market replay validation; do not claim profitability or predictive improvement until out-of-sample results are measured.


Fibonacci Extension context levels 1.272 and 1.618 are exposed when confirmed swing anchors and ATR validity checks are available. They are context-only and cannot independently create direction, forecast target, TP, or signal. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted, not fabricated. Extensions remain context-only; structure and mandatory pullback/MTF/risk validation retain authority.