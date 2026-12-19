# CURRENT AUTHORITATIVE POLICY — 2026-12-19

The user's controlling requirement is **KRYPTOMAN AI — PROACTIVE IMPULSE FORECAST & PRECISION SCALPING ENTRY SPECIFICATION** (14 sections, provided on 2026-12-19). Apply it to the existing KRYPTOMAN architecture and MAIN only. Do not create a second engine, parallel forecast/scanner, bot, project copy, alternate MAIN, or duplicate documentation. Keep current MTF, structural, risk, protection, data-quality and manual-trading filters strict; never relax or bypass them to increase signal count.

Required integrated decision lifecycle: MARKET REGIME DETECTION → PROACTIVE IMPULSE FORECAST → DIRECTION & STRUCTURAL TARGET FORECAST → ADAPTIVE ENTRY ZONE → PULLBACK MONITORING → PULLBACK EXHAUSTION → STRUCTURAL RECLAIM / CONFIRMATION → FINAL ENTRY QUALITY VALIDATION → FINAL LONG/SHORT. Forecasts, prepared zones, touch/confirmation progress, developing setups and NO TRADE are internal only; exception: one deduplicated Telegram reminder may notify that price approaches or enters the Entry Zone of a fully approved scenario, explicitly stating this is NOT a confirmed entry. 1m is entry timing/counter-impulse context only, never global direction. Order flow, order book and external context are optional corroboration, never mandatory decision gates.

Targets and zones must derive from validated structure, actual volatility and available market levels; no fixed universal percentages, fabricated TP, synthetic probability or late price chasing. Every final signal must revalidate scenario freshness/identity, MTF and structure, live price/zone, entry lateness and remaining TP1 potential, structural SL, real TP levels, costs/slippage, liquidity/spread and required Net R/R. Cancel stale, invalidated, exhausted or missed scenarios. Telegram sends final confirmed LONG/SHORT only; manual execution only.

Probability values remain hidden/unavailable until calibrated and independently validated. Collect outcome data and evaluate TP1 hit rate, TP1-before-SL, net expectancy/RR after costs, MAE/MFE, false forecasts, late entries, cancellations, regime, LONG/SHORT and horizon using leak-free out-of-sample historical replay against baseline. Do not enable a new model in signal admission or claim improved accuracy/profitability without demonstrated improvement. Tests must cover forecast → zone → pullback → exhaustion → reclaim → final gate, invalidation/expiry, late entry, adverse/conflicting setups and a valid approved setup. This policy supersedes conflicting legacy requirements below; preserve legacy material only as clearly labeled historical reference.

---

CURRENT POLICY OVERRIDE — 2026-12-19
KRYPTOMAN AI — CRITICAL LOSS PREVENTION & ENTRY QUALITY

This is the active behavioral standard for the existing KRYPTOMAN AI project. It supersedes any conflicting legacy wording below, including older timeframe priorities, signal-admission rules, early Telegram alerts, Entry Zone handling, and TP/SL event rules. Preserve the existing architecture, Supabase, Telegram configuration, and manual-trading model; do not create another bot, engine, or signal system.

MANDATORY DECISION ORDER
4h regime/major structure → 2h confirmation/conflict → 1h structure/risk → 30m local structure/reversal → 15m working-direction confirmation → 5m main signal/impulse → 1m timing and pullback only. 1m must never set global direction. All six core frames (4h, 2h, 1h, 30m, 15m, 5m) must be present, fresh, and pass core validation; missing or invalid any frame means NO TRADE. 1d is optional background context; 1m is validated separately by the entry-forecast path. Confirmed opposing structure on senior frames is a hard veto unless a real structural reversal is confirmed on 30m and a senior frame with 5m/15m structure aligned.

A direction is not enough. Reject late/exhausted entries, price outside the valid Entry Zone, insufficient space to opposing S/R, weak or opposing market participation, dangerous crowding/reversal conditions, invalid structural invalidation, excessive/noisy SL, unreachable or level-conflicted TP, and inadequate Net R/R after fees/slippage. Never distort SL/TP to manufacture approval.

ENTRY LIFECYCLE
1m counter-impulse forecast → objectively calculated Entry Zone → wait for pullback into/near the zone → exhaustion/rejection check → confirmed return in trade direction → final validation. No final signal after the zone is lost or the scenario becomes stale/superseded.

FINAL TELEGRAM GATE
Run immediately before delivery on every signal path, not only the 1m-forecast path. Recheck fresh price/data, scenario timestamp and identity, current MTF/structure, direction, Entry Zone, impulse/reversal risk, participation/crowding, opposing levels, SL/TP geometry, remaining potential, Net R/R, and an existing confirmed position. Any critical failure cancels delivery. Telegram receives only final LONG/SHORT; NO TRADE and preliminary forecasts remain internal. No automatic order execution.

TP/SL events require actual direction-aware market-price touches; unrealized PnL or forecasts are not proof. Performance records include every delivered signal, including losses, with MAE/MFE and available fees/slippage/PnL. Tests must cover adverse cases and at least one valid setup. Never claim readiness or profitability without evidence from executed tests and representative performance data.

# KRYPTOMAN Telegram and Supabase setup

## Telegram — @KRYPTOMAN_AI_bot

Use only the dedicated token for @KRYPTOMAN_AI_bot. Never reuse the legacy agent's token.

For running `python main.py` directly inside Codespaces, provide these values through **Codespaces Secrets** (then restart/rebuild the Codespace so the environment receives them) or a private env file at `/workspaces/KRYPTOMAN/.env` or `/secrets/.env`. You may also set `KRYPTOMAN_ENV_FILE` to an alternate private env-file path. Populated process/Codespaces environment variables take precedence; empty entries in a file do not mask values from a later fallback file.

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

The check reports only whether values are present; it never prints the token or chat ID. MAIN and the checker read `KRYPTOMAN_ENV_FILE` (when set), then the project `.env`, then `/secrets/.env`; already-populated process variables are never overwritten. If using Codespaces Secrets, restart/rebuild the Codespace after changing them so the terminal receives the new environment.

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

## Latest read-only configuration preflight — 18 December 2026 21:54 UTC

Finalize workflow `50396867230` ran the Telegram configuration preflight and Supabase read-only preflight against the synchronized Codespace revision `9536297afb8bbac32ec1faca1fac59a2e96e14b8`; both returned exit code 0. No secrets were printed and no database data was changed. This confirms configuration preflight only; it does not verify end-to-end live Telegram delivery, signal routing, or persistent production operation.

## Current verification reference

Current Codespaces synchronization, offline tests and remaining release gates are maintained in [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md). Re-run the read-only Telegram and Supabase checks above after changing credentials; historical preflight results do not prove current credentials are valid.


## Active Telegram gate — final-only release after 1m entry lifecycle

Telegram receives ONLY the final approved LONG/SHORT trade card plus one deduplicated Entry Zone approach/touch reminder for a still-active, fully approved scenario. That reminder explicitly says it is NOT a confirmed entry. PREPARED_ENTRY_ZONE cards, unapproved zones, repeated price updates, exhaustion/rejection progress, and recovery/break progress remain internal. The final card is deferred until the forecast zone is reached, a distinct 1m exhaustion/rejection candle forms, and a later separate 1m directional break confirms entry timing. The 1m worker never sends the card: it only marks the signal ready. The next unified 5m scan must revalidate current MTF direction, structural conflicts, scenario identity and final approval. Immediately before release, MAIN rechecks fresh ticker status/age, Entry Zone geometry, SL/TP1 and whether price invalidated the setup, already reached TP1 or moved too far beyond the zone. Missing/invalid forecast or failed final market check suppresses delivery. NO TRADE, weak/developing warnings, cancelled/updated/reversal and all other scanner lifecycle events remain internal.


---

KRYPTOMAN CURRENT BEHAVIORAL CONTRACT — 2026-12-19

This current contract is authoritative for runtime behavior. Any earlier conflicting trading rules in this document are HISTORICAL / SUPERSEDED. The detailed operator specification is the user-approved “PROACTIVE IMPULSE FORECAST & PRECISION SCALPING ENTRY SPECIFICATION”; the master Markdown and TXT copies must remain aligned in requirements and language-specific presentation.

REQUIRED EXISTING-BOT FLOW (no duplicate engine, bot, MAIN, or project):
MARKET REGIME → PROACTIVE IMPULSE FORECAST → DIRECTION/TARGET → ADAPTIVE ENTRY ZONE → PULLBACK MONITOR → EXHAUSTION/REJECTION → STRUCTURAL RECLAIM / CONFIRMED RETURN → FINAL ENTRY/RISK GATE → FINAL LONG/SHORT ONLY.

MANDATORY GUARDS:
- Keep all existing MTF, structural, data-quality, crowding/participation, risk and final Telegram gates strict; never bypass or weaken them to increase signal count.
- Required decision frames are fresh and valid 4h/2h/1h/30m/15m/5m. 5m/15m provide working direction; higher frames are mandatory regime/structure vetoes. A critical opposing BOS/MSS/CHoCH or strong structural conflict blocks unless a separately confirmed structural reversal qualifies.
- 1m is entry timing and counter-impulse/pullback lifecycle only; it cannot independently define global direction. Forecast and Entry Zone remain internal, not Telegram alerts. A zone touch alone is never a signal.
- Every final signal must revalidate fresh price/data, forecast identity/age, current MTF/structure, pullback confirmation, Entry Zone, late-entry risk, participation/crowding, opposing levels, structural SL, realistic TP1/2/3, and net R/R after fees/spread/slippage immediately before Telegram enqueue.
- Telegram emits only final LONG or SHORT. Never emit NO TRADE, preliminary forecast, developing/early/weak setup, or unconfirmed signal. No exchange order execution; user trades manually.
- Scenario expires/cancels on invalidation break, stale age, changed market regime/target, lost zone, opposing impulse/structure, or non-realistic TP1. Never chase price or manufacture TP/SL geometry.
- Probability figures are prohibited unless calibrated and tested on out-of-sample historical data. Directional score/confidence is not win probability.
- Validation must include historical replay without future-data leakage, TP1-before-SL, net results after costs, MAE/MFE, late-entry and false-forecast rates, separate LONG/SHORT/regime breakdown, tests for adverse cases and at least one valid setup. Offline unit tests alone do not certify profitability or 24/7 readiness.
- Codespace and GitHub source must be verified by exact HEAD and file hashes; compile, import, full regression, live Telegram, sustained runtime and historical performance are distinct release checks.

Do not create backup copies or duplicate documentation. Preserve secrets, user data, Supabase and Telegram identity/configuration.