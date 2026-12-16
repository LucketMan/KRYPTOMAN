# KRYPTOMAN source audit — 15 December 2026

## Scope and controlling specification
Audited branch `kryptoman/adaptation` in `LucketMan/KRYPTOMAN`, the Python source tree, regression tests, Markdown/TXT documentation, Supabase migration, and Codespaces apply workflow. The controlling policy is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md); [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt) is its plain-text counterpart. KRYPTOMAN remains separate from the legacy KRYPTONITE project.

## Source and regression status
The branch contains the runtime modules, dedicated Telegram/Supabase integrations, migration, workflows and regression tests. The latest source revision audited is `965b63b2b5fd6be2888b3942c30d12acc01bb1ad`.
- Dynamic Bybit USDT perpetual universe selects up to 10 symbols; no fixed-list fallback.
- Eight timeframes are configured: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. 1m is timing/context only; 1d is context only.
- Five deterministic technical families use caps 2.5 / 2.0 / 2.0 / 2.5 / 1.0; correlated indicators do not create extra votes.
- Unified MTF gate requires 4/5 aligned families, each counted family supported on at least two intraday frames, agreement on 5m/15m/30m, support from 1h or 4h, two distinct contiguous completed 5m candles, and the specified opposing-CHoCH vetoes.
- Missing, stale or invalid mandatory data fails closed. Entry, structural invalidation SL and all three TPs must be structurally justified. ATR may add a buffer but cannot replace the structural stop.
- TP travel floors are 0.30% / 0.50% / 1.00%; costs, funding, tick rounding and TP2 Net R/R >=1.50 are checked.
- Profit protection tracks favorable-price and net-PnL peaks and requires material giveback plus a fresh technical threat. It is alert-only.
- Only one user-confirmed OPEN position per symbol is permitted. After fill confirmation, the symbol is excluded from new LONG/SHORT entry scanning until confirmed closure; position monitoring and reversal-risk alerts continue.
- Telegram uses the watch-signal -> manual fill confirmation -> position monitoring flow. Stopping monitoring does not close an exchange position.
- Order Book, OI, funding, blockchain, whales and news are supplemental context only. Exact legacy Order Book score equivalence remains pending the user's reference implementation.
- No private Bybit account access, wallet access, automatic orders, position sizing, leverage recommendation or LLM-based trade decisions.

## Verification results
- Offline CI on revision `965b63b2b5fd6be2888b3942c30d12acc01bb1ad`: **PASS** (218 passed, 10 skipped, 14 subtests passed); Python compilation and Ruff undefined-name checks passed.
- Previous Codespaces apply run `49418970444`: source synchronization, dependency installation, compilation and offline tests completed; run failed at the Supabase step before the database password was corrected.
- Telegram identity check previously passed for `@KRYPTOMAN_AI_bot` and the configured private destination.
- Supabase check rerun `49418771167` after the password/secret update: **PASS**. PostgreSQL connection established; required columns in `public.knowledge_memory` and `public.market_observations` verified; read permissions verified; no data changed. This check used source revision `9619c7b65f675e3acc1a2f0374ea5daba7b9e4ea`.
- Latest-branch Supabase verification: **PASS** in run `49541564427` on revision `965b63b2b5fd6be2888b3942c30d12acc01bb1ad`. PostgreSQL connection and read permissions passed; no data was changed.
- Latest Codespaces apply: run `49541564460` on revision `965b63b2b5fd6be2888b3942c30d12acc01bb1ad`: **PASS**. The latest source files were synchronized; compilation, offline tests, Telegram identity and Supabase connectivity/read permissions were verified. Codespaces snapshot run `49541565008` also completed successfully.

## Documentation audit and cleanup
The master Markdown and TXT specifications agree. README, compliance matrix, setup instructions and this audit are kept aligned with the controlling specification and live verification evidence. The standalone MTF correction note duplicates rules now incorporated into the master specification and is removed; the historical correction remains represented by the controlling specification and regression tests. No source module, test, migration or workflow was identified as safe to delete.

## Remaining release gates
Historical/backtest signal-quality evaluation and sustained 24/7 soak testing remain to be verified. Offline tests and database connectivity do not prove trading performance or 24/7 stability.

**Release status: NOT PRODUCTION-READY.**


## 16 December 2026 — targeted re-audit: TP false alerts and reversal visibility

### Confirmed source defects
1. **TP state was not enforced by the monitor.** Position creation persists `tp1_hit_at_confirmation`, `tp2_hit_at_confirmation` and `tp3_hit_at_confirmation`, but `_position_target_level_events()` previously ignored those flags and did not validate each target against the actual reported fill. This allowed invalid/already-accounted targets to be reconsidered as fresh TP events. The position monitor uses Bybit ticker Last Price for TP checks and Mark Price for PnL/SL; both values are carried in the alert payload.
2. **Early 1m market warnings were intentionally hidden.** `_emit_early_market_warnings()` only wrote local audit records and explicitly reported Telegram suppression. `telegram.send_system_event()` independently returned `SUPPRESSED_LOCAL_ONLY` for `MARKET_EARLY_WARNING`. The unified scenario builder also did not carry the 1m event into the final signal-quality gate. Therefore an opposite early 1m event could be observed internally without being shown to the user or blocking a conflicting candidate.
3. **Position reversal state trusted a boolean assessment flag.** The state-advance function did not independently verify that the assessment contained fresh post-entry primary 5m/15m confirmation before emitting an early position warning. The assessment producer already attempted this check; the state transition now fails closed if the confirmation metadata is absent.

### Changes applied on this branch
- TP alerts now require a positive actual entry, correct target side relative to that fill, a fresh valid Last Price crossing, and an unset per-target hit flag. Each TP is marked hit once; a target already hit at confirmation is not announced again.
- Strong opposite-side 1m early events are attached to the unified symbol report, delivered to Telegram with deduplication, and block a conflicting new LONG/SHORT candidate as NO TRADE while the event remains active.
- Position-level early reversal alerts now require explicit post-entry primary confirmation metadata and at least one opposing 5m/15m frame. A lone 1m move cannot trigger a position reversal alert.
- Updated Markdown and TXT master specifications, compliance document, regression tests and CI workflow.

### Evidence limitation
The uploaded runtime snapshot `1 (2).txt` does not contain a matching `TP1_HIT`, `TP2_HIT`, `TP3_HIT` or `TP*_LEVEL_REACHED` event. It therefore cannot identify the exact ticker values that caused the user's reported false TP message. The source defects above are confirmed independently; the precise live incident still requires the Telegram event payload/runtime log containing position ID, entry, all TP levels, Last Price, Mark Price and event timestamp.

### Verification status
- GitHub Actions run `49776379506` on commit `3beeac1424f80aa66c9dc6c0c29b2af323121408`: **PASS**. Python compilation passed; full offline suite: **229 passed, 10 skipped**.
- Regression coverage includes TP target arming/recrossing, invalid target geometry, pre-entry opposite 1m warning delivery and scenario veto, post-entry candle-open timing, and primary-timeframe-only reversal state transitions.
- This is offline verification only. The fixes remain on branch `fix/tp-false-alerts-and-preentry-reversal`; they have not been merged into `fix/position-risk-reversal` or synchronized into the user's Codespace. No live Telegram/Bybit run has verified the incident end-to-end.
- Historical signal-quality/backtest review and 24/7 soak testing remain release gates. No claim is made that signals are guaranteed accurate or profitable.

**Release status: NOT PRODUCTION-READY pending branch integration, live event verification, historical quality review and 24/7 soak testing.**


### Additional fail-closed safeguards — 16 December 2026
- **TP arming:** a position's first fresh Last Price observation cannot itself trigger TP, even if it is already beyond the target. Each target is armed only after the monitor observes a price on the unhit side; a later fresh quote must cross the target. This prevents a false immediate TP caused by a stale/invalid target or a first quote already beyond it. It deliberately prefers a missed first crossing over a false claim of a TP hit.
- **Post-entry reversal timing:** the 5m and 15m evidence candles must have opened at or after the actual fill timestamp. A candle that began before the user opened the position is excluded even if it closes after the fill. This avoids treating mostly pre-entry movement as an immediate reversal of a newly opened position.
- Added regression coverage for first-quote-beyond-TP, target arming/recrossing, and candles that straddle the fill time.


### Final reversal-state timing rule
The state machine now advances, confirms, or clears position reversal only when a new completed 5m/15m primary snapshot arrives. A changing 1m candle alone cannot advance, clear, or confirm the position reversal state. The independent 1m early-market warning remains pre-entry context and a veto against a conflicting fresh entry.

## 16 December 2026 — additional integration hardening

- Reversal gate clarification: the final quality evaluator already blocked a conflicting candidate when `early_market_warning` existed. The missing coverage was in the detector itself: a strong 1m three-family impulse with a matching closed candle could be discarded if no BOS/CHoCH, liquidity/Keltner event or volume spike was present. The detector now emits a pre-entry veto event for that independently corroborated case; it remains a warning/veto, never an entry signal.
- TP crossing hardening: a stored armed flag alone is no longer enough. Each TP requires a persisted prior Last Price on the unhit side and a later fresh Last Price crossing the target. The alert payload now carries the TP level, previous Last Price and a crossing-verification flag for diagnosis.
- Added regression tests for the three-family 1m impulse veto and for a stale armed TP flag without a prior unhit-side price.
- Telegram TP alerts now display the verified previous Last Price, current Last Price and TP target. A first post-open quote or a stale armed flag cannot create a TP event without a prior unhit-side observation and a subsequent crossing.
- Verification after all source/test changes: workflow `49779250393` passed on commit `f51ef196c299eed026cdac91b3304f890a32e641` (233 tests passed, 10 optional tests skipped; core compilation passed). This is not a production-readiness declaration; the branch remains separate from the active Codespace until synchronized.
