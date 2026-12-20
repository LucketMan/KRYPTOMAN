# STRICT CURRENT POLICY — 20 DECEMBER 2026 — FULL MINUTE-FRAME EXCLUSION

The only active trading frames are **4h → 2h → 1h → 30m → 15m → 5m**. 1m and 2m are
fully excluded, including optional refinement/context: they are not fetched or analyzed
for trade decisions and cannot influence direction, forecast, Entry Zone, confluence,
ATR/zone width, SL/TP, risk, confirmation, invalidation, signal release, delay, block,
cancel, Telegram or scenario state. No 1m→2m aggregation, minute lifecycle, candle-close
wait, minute retest or counter-impulse requirement exists. All later legacy sections in
this document that mention minute-frame trading inputs or minute confirmation are
historical only and superseded by this block.

MAIN is the sole engine. It proactively forecasts a structurally plausible pullback/retest
zone from validated six-frame MTF structure, confirmed 5m+ swings, support/resistance,
BOS/CHoCH/MSS, liquidity levels and volatility context. Entry Zone, structural SL and
real structural TP are calculated before price touches the zone; zone touch is not a
publication prerequisite. Preserve existing quality/data/MTF/risk filters. Telegram emits
only final actionable LONG/SHORT cards; user manually opens trades. No auto execution,
wallet access, leverage or position sizing. Do not claim production readiness or
profitability solely from unit tests.

---

# CURRENT TRADING DECISION POLICY — 2026-12-20

This document's operational/trading guidance is subordinate to the current KRYPTOMAN policy: only 4h → 2h → 1h → 30m → 15m → 5m may influence a trade. 1m and 2m are completely excluded from fetching, aggregation, direction, forecasting, Entry Zone, SL/TP, risk, confirmation, invalidation, signal gating or delay. No minute candle close or separate minute retest lifecycle is required.

MAIN is the sole deterministic decision engine; the predictive Entry Zone must be structurally grounded and calculated before price reaches it. Preserve all MTF, structure, data-validation and risk filters. Telegram scanner messages are final actionable LONG/SHORT only; no interim status, early-warning or zone-approach messages. User opens trades manually; no auto-execution, leverage or position sizing. For detailed policy, see README.md and MASTER_TRADING_SPEC.md.

---

# ACTIVE TRADING POLICY — 19 DECEMBER 2026

The sole active trading standard is MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt: the user's nine-section rule “KRYPTOMAN AI — Правило поиска коррекционных импульсов для входа в основное движение”.

Active runtime interpretation:
- Main direction and structure follow 4h → 2h → 1h → 30m → 15m → 5m.
- 1m is limited to observed local counter-impulses, corrective structure, confirmed local extremes and refinement of a structural limit-entry zone. It never sets the main direction.
- A counter-move on 1m is not automatically a trend reversal or a reason to cancel the higher-timeframe scenario.
- Entry, SL and TP levels must be structurally grounded; ATR/volatility is context/buffer, not a substitute for structure. Fibonacci is used only when confirmed by structure.
- Preserve all existing MTF, technical-family, participation, data-quality, liquidity, structural and risk filters. Do not loosen them to increase signal count.
- Scanner Telegram may send only final approved LONG/SHORT cards. Prepared-zone, approach/touch, early-warning, intermediate-confirmation, missed-entry and internal NO TRADE events are not sent.
- Manual exchange actions only. Position-monitor events remain separate and require the user's explicit position confirmation.

Any following dated audit, status snapshot or legacy section that mentions the proactive 1m forecast lifecycle, mandatory 1m exhaustion/reclaim confirmation, prepared-zone/approach reminders or other conflicting behavior is historical and superseded. Do not treat those passages as current runtime requirements.

---

## HISTORICAL RECORDS — NOT ACTIVE POLICY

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


## HISTORICAL — SUPERSEDED TELEGRAM GATE (old 1m entry lifecycle)

HISTORICAL — SUPERSEDED: Telegram previously received the final approved LONG/SHORT trade card plus one deduplicated Entry Zone approach/touch reminder for a still-active, fully approved scenario. That reminder explicitly says it is NOT a confirmed entry. PREPARED_ENTRY_ZONE cards, unapproved zones, repeated price updates, exhaustion/rejection progress, and recovery/break progress remain internal. The final card is deferred until the forecast zone is reached, a distinct 1m exhaustion/rejection candle forms, and a later separate 1m directional break confirms entry timing. The 1m worker never sends the card: it only marks the signal ready. The next unified 5m scan must revalidate current MTF direction, structural conflicts, scenario identity and final approval. Immediately before release, MAIN rechecks fresh ticker status/age, Entry Zone geometry, SL/TP1 and whether price invalidated the setup, already reached TP1 or moved too far beyond the zone. Missing/invalid forecast or failed final market check suppresses delivery. NO TRADE, weak/developing warnings, cancelled/updated/reversal and all other scanner lifecycle events remain internal.


---

KRYPTOMAN CURRENT BEHAVIORAL CONTRACT — 2026-12-19

This current contract is authoritative for runtime behavior. Any earlier conflicting trading rules in this document are HISTORICAL / SUPERSEDED. The detailed operator specification was the historical “PROACTIVE IMPULSE FORECAST & PRECISION SCALPING ENTRY SPECIFICATION”; the master Markdown and TXT copies must remain aligned in requirements and language-specific presentation.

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

## ACTIVE TRADING POLICY OVERRIDE — 2026-12-19
This current rule overrides any older or historical trading-policy statement in this document: KRYPTOMAN establishes the global direction from validated, senior-first MTF structure 4h → 2h → 1h → 30m → 15m → 5m. 1m has zero directional vote and is used only to detect/classify a local counter-impulse, correction and confirmed swing/liquidity endpoint for the prospective limit-entry zone. A final scanner LONG/SHORT is allowed only when the validated 1m corrective context and structural entry zone exist, the main MTF scenario remains intact, and all existing data, structure, liquidity, cost, SL/TP and Net R/R filters pass. Generic S/R or Fibonacci cannot replace a missing 1m correction-entry anchor. Ordinary 1m counter-movement does not flip or cancel the main trend; confirmed structural break does. Scanner Telegram sends final LONG/SHORT only; intermediate forecasts/zone states remain internal. No automatic exchange execution. Historical audit text below remains historical and is not a substitute for this active policy.
