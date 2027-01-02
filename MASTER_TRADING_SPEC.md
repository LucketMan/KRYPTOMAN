# KRYPTOMAN AI — MASTER TRADING SPECIFICATION
Date: 20.12.2026
Market: Bybit USDT Perpetual
Execution: manual by user only
Status: authoritative current policy

## 1. Purpose
KRYPTOMAN is a deterministic Python market-analysis agent. It must use validated market structure to infer a probable LONG or SHORT scenario, prospectively calculate a structurally justified pullback/retest Entry Zone, structural SL and real TP1/TP2/TP3, and send a final actionable signal after existing quality gates pass. It must not wait for price to touch the planned zone before calculating or publishing the scenario. User decides and manually opens the trade.

## 2. Active timeframes and strict exclusion
Main working frames: **1h → 30m → 15m → 5m**. Directional scenario is derived from weighted **1h/15m** evidence, with 15m as the scenario-side anchor. The 30m frame supplies liquidity/levels and structural-conflict checks; 5m is mandatory for execution, Entry Zone geometry and SL/TP refinement, but neither 30m nor 5m is a directional vote.
Optional contextual frames: **4h and 2h**. They may add regime/structure context and confidence, but are never required for signal admission, direction, Entry Zone, final approval or Telegram release. Missing, neutral, or directionally conflicting 4h/2h alone must not block a qualified main-frame scenario.

1m and 2m are completely excluded—not optional refinement, diagnostics, confluence, context, or timing. They must not be fetched/analyzed for trading, aggregated, or influence direction, impulse/correction forecast, Entry Zone or entry reference, zone width/ATR, structural SL/TP, risk or Net R/R, quality/MTF/structure filters, signal approval or final market gate, confirmation, invalidation, scenario state, signal queue, Telegram or position protection, waiting, delay, block, cancellation or release. No 1m/2m candle-close, retest, rejection, recovery, counter-impulse or separate lifecycle may be required. Legacy helpers may remain only as disabled compatibility stubs; no active call path may consume minute data.

## 3. MTF roles and admission
- 1h: main-frame trend, impulse, market structure and continuation/reversal context.
- 30m: liquidity, key support/resistance and genuine structural-conflict checks; it is not a directional vote.
- 15m: scenario structure, directional/quality support and pullback context.
- 5m: execution reference, local confirmed swings, Entry Zone geometry and structural SL/TP refinement. It is not a weighted directional vote, but its technical-family evidence is aggregated with 15m in the 4-of-5 quality/admission gate; therefore 5m can qualify or block signal release without independently choosing LONG/SHORT.
- 4h/2h: optional background/context only. Their agreement raises confidence; neutral, unavailable or direction-only disagreement is not a veto. They cannot create a signal by themselves or replace main-frame quality, structure, risk or Data Validation.
Preserve existing main-frame MTF, 4-of-5 technical-family (evidence aggregated from 5m and 15m), Data Validation, BOS/CHoCH/MSS and genuine structural-conflict checks. Do not require all main frames to have identical direction when a difference is a normal correction/pullback; assess structure and risk rather than blindly vetoing.
- **15m scenario-structure anchor (hard gate):** the 15m market-structure family must agree with the proposed direction, or the 15m frame must contain an explicit same-direction BOS/MSS/CHoCH. A 4-of-5 indicator-family majority cannot override opposing or unavailable 15m structure. If neither condition is met, reject the scenario before Entry Zone approval and Telegram release. This is a structure-quality gate, not a candle-touch or minute-timeframe confirmation.
- **5m scalp execution gate:** require a fresh live Bybit ticker no older than 5 seconds and a valid live bid/ask spread no wider than 0.08%. Missing, invalid or wider quotes are NO TRADE. The final Telegram gate independently rechecks the 15m structure-anchor flags; upstream approval alone is insufficient.

## 4. Proactive scenario and Entry Zone
MAIN remains the only decision engine. Using validated main-frame (1h/30m/15m/5m) structure and optional 4h/2h context, confirmed 5m+ swings, support/resistance, BOS/CHoCH/MSS, liquidity levels, volatility and existing technical-family evidence:
1. infer likely direction from weighted 1h/15m evidence (15m scenario anchor) and structural continuation/reversal scenario;
2. estimate a plausible correction/pullback/retest toward structural entry confluence;
3. calculate a prospective Entry Zone before its touch, anchored to actual MTF S/R or confirmed swings—not a random current-price band or synthetic ATR target;
4. select the best valid entry candidate using structural confluence, freshness, distance and risk geometry;
5. calculate structural invalidation/SL and real structure-based TP1/TP2/TP3;
6. include fees, slippage and known funding in Net R/R; unknown funding remains explicitly unavailable, not fabricated;
7. re-evaluate and cancel/recalculate from main-frame structure; 4h/2h may add context but cannot independently invalidate a scenario when structure, price freshness or risk geometry invalidates the plan.

ATR is volatility/zone-width context only. Fibonacci is confluence only and cannot create an entry/target without confirmed structure. If a valid entry, structural stop/targets, or minimum Net R/R is missing, reject rather than invent levels. Forecast probability and time horizon are currently not statistically calibrated; do not present heuristic structure as a proven probability.

## 5. Signal release and Telegram
After the approved MTF scenario and existing data, structure, financial and risk filters pass, send a final actionable LONG/SHORT without waiting for a later zone touch or minute candle.

Signal card must contain symbol, side, Entry Zone, entry reference, SL, TP1/TP2/TP3, concise structural rationale, key levels and expected scenario path. Telegram sends only final actionable LONG/SHORT cards. No separate ENTRY_APPROACH, proximity or zone-arrival notices are sent; Entry Zone lifecycle tracking remains internal and cannot gate or delay signal release. No NO TRADE, WATCH, DEVELOPING, EARLY MOVEMENT, weak setup or internal diagnostics. Preserve deduplication, stale-scenario, conflicting-signal and fresh final-gate protections.

## 6. Invalidation
If validated main-frame (1h/30m/15m/5m) structure changes, recalculate or cancel the plan. 4h/2h provide additional context but do not automatically cancel it. Never keep publishing an old zone as active. Do not send an opposite signal without a confirmed structural basis. Minute data cannot invalidate, cancel or reverse a scenario.

## 7. Scalp execution economics and safety
- Use conservative per-side execution cost: taker fee + slippage allowance + half the live quoted spread. The round-trip model therefore includes one full spread in addition to fees/slippage; the final gate recomputes Net R/R from the live quote.
- The 0.08% maximum spread and 5-second ticker freshness are strict execution-quality ceilings, not promises of fill quality or profitability. No signal is forced when the market cannot meet them.
- The final gate requires explicit `scenario_structure_aligned=true` and `scenario_structure_conflict=false` from the 15m scenario anchor, in addition to all existing structural, freshness, target and Net R/R checks.

## 8. Manual execution and safety
No exchange order execution, wallet/private account access, automatic position opening/closing, leverage setting or position sizing. User opens and manages the trade manually. Position protection uses validated post-entry primary MTF structure and user-confirmed position context, never minute warnings.

## 9. Architecture
Integrate into existing MAIN and current modules. No second scanner, parallel trading engine, or LLM-based trade decisions. Update Python, tests, README, MD/TXT and any JSON/JSONL config/spec files together. Historical documents must be clearly marked archival and must not contradict this current policy.

## 10. Required regression tests
1. LONG and SHORT approval work without 1m/2m fields.
2. Missing minute data cannot block, delay or cancel a valid MTF signal.
3. Minute fields cannot change direction, Entry Zone, zone width, SL/TP, risk, invalidation or Telegram status.
4. 1h/15m determine directional scenario; 30m provides liquidity/levels and structural-conflict checks; 5m provides execution/Entry Zone/SL/TP; 4h/2h are optional context only.
5. No minute-to-two-minute aggregation or minute lifecycle is active.
6. Final signal can pass MTF/structure/risk/fresh-price gates immediately; no later touch/candle requirement.
7. Structural Entry Zone exists before price touches it and uses validated MTF S/R or 5m+ swings.
8. Senior structure change causes recalculation/cancellation.
9. SL and TP are structure-grounded; no artificial targets; Net R/R and cost gates remain.
10. Telegram receives only final actionable LONG/SHORT cards; ENTRY_APPROACH and other Entry Zone lifecycle notices remain internal and are never delivered.
11. Dedupe, stale-scenario and opposite-signal protections remain.
12. Existing quality thresholds are not weakened.

## 11. Audit and launch status
A successful compile/test or Codespaces sync does not prove profitability, live Telegram delivery, forecast calibration, or 24/7 reliability. Report exact commit, changed files, test results and outstanding end-to-end/live-validation issues. Do not claim production readiness until actual signal creation, final gate, Telegram delivery simulation and repeated live-data dry runs are verified on the same SHA.


## 12. Краткое русское уточнение текущего правила

Направление сценария определяется взвешенным анализом 1h/15m, где 15m — опорный таймфрейм. 30m отвечает за ликвидность и уровни, 5m — за исполнение, Entry Zone и SL/TP; 30m и 5m сами по себе не задают направление. 4h и 2h — только дополнительный контекст. 1m и 2m полностью исключены: они не могут участвовать в прогнозе, направлении, Entry Zone, ширине зоны, SL/TP, риске, подтверждении, инвалидации, задержке или Telegram. Никаких минутных свечей, ожидания касания, ретеста или встречного импульса как обязательного условия нет.

Бот заранее оценивает вероятное основное движение и структурную коррекцию/откат, строит перспективную **лимитную Entry Zone** по подтверждённым уровням MTF S/R и swing-структуре 5m+, затем рассчитывает структурный Stop Loss, TP1, TP2 и TP3. Зона формируется до её касания; касание не требуется для публикации одобренного сценария. Не выдумывать цели и не ослаблять фильтры качества, Data Validation, MTF, структуры, риска и Net R/R.

Пользователь вручную открывает сделку. Telegram отправляет только финальный actionable LONG или SHORT с инструментом, направлением, Entry Zone, точкой входа, SL, TP1/TP2/TP3, кратким обоснованием и сценарием движения. Отдельные уведомления ENTRY_APPROACH о приближении цены к зоне или входе в неё не отправлять. Отслеживание Entry Zone остаётся внутренним и не задерживает, не блокирует и не изменяет LONG/SHORT. NO TRADE, WATCH, DEVELOPING, EARLY MOVEMENT и внутренние диагностические сообщения не отправлять. Основная структура 1h/30m/15m/5m изменяет, пересчитывает или отменяет сценарий; 4h/2h лишь дополняют контекст и не блокируют сами по себе; 1m/2m не могут влиять на сценарий. Вероятность и горизонт прогноза не статистически откалиброваны.

## Implementation alignment — 01.01.2027
The active MTF evaluator follows the role split above: weighted direction uses 1h and 15m; 30m contributes liquidity/structure conflict evidence; 5m contributes execution geometry and the five-family quality gate. 4h/2h remain optional context and 1m/2m remain excluded. Historical trading-code revision at that checkpoint: `b4222e6171f25471b2fb3250de1cd43907c6d328`; exact repository/Codespaces HEAD audited: `622369228d7c20cf941e763e713125ffcaf53cff`.

## Final verification snapshot — 01.01.2027

- Exact GitHub/Codespaces HEAD: `622369228d7c20cf941e763e713125ffcaf53cff`; live Codespaces HEAD matched exactly.
- Full Codespaces repository audit: run `53169287346` — success. 98 safe files inventoried; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local runtime/data/config extras preserved. All 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8.
- Codespaces apply: run `53169048562` — success. Compile/import, offline regressions, correction-entry/auxiliary tests and three-cycle public Bybit pipeline invariants passed. Codespaces Git sync finalize: run `53169261600` — success. Position risk/reversal regression: run `53169048501` — success (71 passed).
- Regression groups in the full audit: 83 passed/1 skipped/14 subtests; 90 passed; 136 passed/9 skipped; correction-entry/Telegram 66 passed. Audit summary: 375 passed, 10 skipped, 14 subtests.
- Fresh public Bybit dry-run: run `53169287269` — success; 3 cycles, 10 symbols, 30 reports. 4 directional candidates and 3 preliminary signal approvals were observed, but 0 passed the final pipeline gate. No Telegram messages or exchange orders were sent; both were disabled in dry-run.
- Active MTF roles: weighted direction from 1h/15m with 15m scenario anchor; 30m liquidity/levels and structural-conflict checks; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes; 4h/2h are optional context; 1m/2m are excluded.
- Historical no-lookahead replay, forecast calibration, actual Telegram end-to-end delivery and long-duration 24/7 reliability remain unverified. This audit is not proof of profitability and is not production/real-money launch approval.


## Current repository and Codespaces checkpoint — 01.01.2027

Verified source / Codespaces HEAD: `49b4bf2f20dc220c1d7e58a5d687e5cba1bdde49`. Codespaces sync-finalize run `53170849554` and full repository audit run `53170878672` both completed successfully against this HEAD.

- 98 safe files inventoried; MISSING=0; DIFFERENT=0; reference and live HEAD identical; tracked worktree clean.
- 11 local runtime/data/config extras preserved. All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8. JSON: 2 valid; JSONL: 2 valid; no format/pair errors.
- MAIN import and compile passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 91 passed; 136 passed / 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Fresh Bybit dry-run `53170878566`: 3 cycles, 30 reports, 11 distinct symbols; 12 preliminary approvals, 0 final approvals, 0 Telegram queue entries. Telegram and orders were disabled. `temporal_gate_verified=false`; no temporal observations were performed.

This confirms repository integrity, code import/compile and automated regressions. It does not prove live signal delivery, multi-scan temporal confirmation, profitability or long-duration reliability. Historical no-lookahead replay with fees/slippage/funding and forecast calibration remain unverified. Do not treat this checkpoint as production/real-money launch approval.


## Current verified repository / Codespaces checkpoint — 01.01.2027

This checkpoint supersedes all earlier status snapshots in this document. Exact verified GitHub main and live Codespaces HEAD at audit time: `9c144cbfb54e312d7bcceebca2e5a6d20b20fb80`.

- Codespaces sync-finalize workflow run `53180251272`: SUCCESS; live branch `main`, live HEAD exactly matches GitHub main.
- Full Codespaces repository audit run `53180282349`: SUCCESS on the same HEAD. Reference/live HEAD matched; source hash comparison passed; MISSING=0; DIFFERENT=0; tracked worktree clean.
- Audit inventory: 99 safe workspace files; 11 local-only runtime/data/config/runner-template extras were preserved rather than deleted. These include SQLite/runtime state, JSONL market/news logs and locks, local VS Code settings and runner templates. They are intentionally outside the tracked source tree.
- Documentation/format audit: all 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8; 2 JSON files and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compile and MAIN import passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 93 passed; 134 passed / 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Telegram and Supabase read-only configuration preflight both exited 0. Codespaces focused safety regression group: 106 passed.
- Fresh public Bybit dry-run run `53180282401`: 3 scan cycles × 10 symbols = 30 reports; 14 directional candidates; 10 preliminary signal approvals; 14 structural Entry Zones observed; 0 final-approved signals; 0 Telegram queue entries; 0 exchange orders; 0 safety violations. Telegram delivery was simulated only; no external message was sent.
- Temporal confirmation was NOT verified: the three cycles reused the same closed 5m candle timestamp, temporal observations were 0, and `temporal_gate_verified=false`. Do not describe this as multi-cycle temporal validation.
- The dry-run proves pipeline invariants and successful market-data analysis only. It does not prove a correct live signal, forecast accuracy, win rate, profitability, real Telegram delivery or 24/7 reliability.

## Remaining release blockers

1. Complete historical no-lookahead replay with fees, spread, slippage and funding.
2. Calibrate forecast probability and horizon on a separate validation set; do not treat indicator dominance as success probability.
3. Verify true temporal confirmation across distinct closed-candle timestamps and normal scan intervals.
4. Diagnose why all 30 reports were rejected before final approval, including the 4-of-5 technical-family gate and final opposing-structure gate. Improve signal quality only through measured evidence; do not weaken safety gates to force signals.
5. Validate Entry Zone lifecycle, stale/consumed target handling, SL invalidation and TP reachability on historical and forward paper data.
6. Perform controlled end-to-end Telegram delivery verification and longer-duration 24/7 reliability testing.

No automated exchange execution, exchange orders or private account access were used. This checkpoint is not a profitability certification and does not authorize real-money trading.


## Latest post-documentation same-head verification — 01.01.2027

Verified code baseline and synchronized documentation HEAD: `e1d3c3e8ba0d59fa921b25123ba19fe5ad3dcbb7`.

- Codespaces sync-finalize run `53180963674`: SUCCESS; live branch `main`, exact HEAD synchronized.
- Full Codespaces repository audit run `53180993182`: SUCCESS on exact GitHub/Codespaces HEAD `e1d3c3e8ba0d59fa921b25123ba19fe5ad3dcbb7`.
- Source comparison: MISSING=0, DIFFERENT=0, source hash comparison PASS, tracked worktree CLEAN. Audit inventory: 99 safe workspace files; 11 local-only runtime/data/config/runner-template extras were preserved intentionally.
- All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compile and MAIN import passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 93 passed; 134 passed / 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Telegram and Supabase read-only configuration preflight: both exit 0. Post-sync focused safety smoke: 106 passed.
- Fresh public Bybit dry-run run `53180993161`: 3 scan cycles × 10 symbols = 30 reports; 16 directional candidates; 13 signal candidates; 3 final-approved cycle results representing one recurring HYPEUSDT LONG scenario; 1 simulated queue insertion; 0 external Telegram messages; 0 exchange orders; 0 safety violations.
- The same HYPEUSDT scenario repeated across all three cycles. The cycles used the same closed 5m candle timestamp; temporal observations remained 0 and `temporal_gate_verified=false`. This is not proof of multi-scan temporal confirmation. The strategy intentionally does not wait for two new 5m candles before creating a scalp scenario.
- This dry run validates the live-data pipeline and one simulated final-gate pass. It does not prove that the signal would win, that its SL/TP are statistically sound, or that Telegram delivery and long-duration reliability work in production.

## Outstanding work — do not treat as launch approval

1. Historical no-lookahead replay with fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol / per-direction performance statistics.
3. Review the repeated HYPEUSDT candidate and ensure duplicate suppression / signal lifecycle behaves correctly across actual scan intervals.
4. Validate Entry Zone freshness, SL structural invalidation, TP reachability and net execution costs using historical and forward paper results.
5. Controlled end-to-end Telegram delivery test and longer-duration 24/7 reliability test.

No exchange execution or private account access was used. This verification is not a profitability certification and does not authorize real-money trading.


## Latest implementation verification — 01.01.2027

This is an implementation-status addendum only; Sections 1–12 above remain the authoritative trading policy. Verified trading-code baseline: `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2`.

- Full Codespaces repository audit `53190955277`: SUCCESS; GitHub/Codespaces HEAD matched, source hashes matched, MISSING=0, DIFFERENT=0, tracked worktree clean. All 9 required MD/TXT pairs were byte-identical; 26 Markdown/TXT files valid UTF-8; JSON/JSONL validation and MAIN compile/import passed.
- Regression groups on the verified code baseline: 83 passed/1 skipped/14 subtests; 94 passed; 134 passed/9 skipped; 72 passed. Total 383 passed, 10 skipped, 14 subtests.
- Codespaces apply smoke `53191562963` on documentation-only HEAD `66b2b8e`: 3 cycles, 30 reports, 10 symbols, 9 directional candidates, 3 preliminary candidates, 0 final-approved scenarios, 9 prospective Entry Zones, 0 Telegram queue entries, 0 safety violations and 0 exchange orders. No external Telegram message was sent; trading-Python source baseline remains `bbd07c6`.
- Follow-up fresh public Bybit validation `53191026039`: SUCCESS; 3 cycles, 30 reports, 11 symbols, 5 preliminary candidates, 0 final-approved signals and 0 Telegram queue insertions. The final gate rejected all five; stale TP1 paths were among the rejection reasons. Zero safety violations, exchange orders or external Telegram messages.
- The repeated scans reused the same closed 5m candle timestamp. Temporal state is `NOT_REQUIRED_BY_POLICY`; no multi-snapshot stability test was performed and no two-candle waiting requirement is introduced.
- Historical no-lookahead replay, independent out-of-sample metrics, forecast calibration, realized Entry Zone/SL/TP lifecycle, controlled external Telegram delivery and long-duration 24/7 paper reliability remain unverified. A separate hosted-runner Bybit request returned HTTP 403 and is not market evidence.
- The technical checks do not prove profitability and do not authorize real-money trading.


## Latest exact-head validation — 01.01.2027

- Documentation/workflow HEAD: `66b2b8e379c24094c7addb9d8320e3c6a5917d91`; trading-Python source baseline: `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2` (no Python logic changes after this baseline).
- Codespaces apply `53191562963`, sync-finalize `53192035481`, full Codespaces audit `53192061881`, and position-risk regression `53191563076`: SUCCESS.
- Full audit: 99 safe workspace files; exact GitHub/Codespaces HEAD match; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local-only runtime/data/config extras preserved. The unnamed 2.47 MB UTF-8 file `-` (24,614 lines) begins with a Telegram identity-verification marker and remains preserved for owner review.
- All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[]. Python compileall and MAIN import passed.
- Regression groups: 83 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed. Total: 383 passed, 10 skipped, 14 subtests.
- Latest dedicated public Bybit validation `53192148789`: SUCCESS; 3 cycles, 28 reports, 10 symbols, 8 directional candidates, 3 preliminary candidates, 0 final approvals, 8 prospective Entry Zones, 0 Telegram queue entries, 0 safety violations and 0 exchange orders. Two distinct closed 5m timestamps were observed across the cycles; temporal state was `NOT_REQUIRED_BY_POLICY`, so this did not test a temporal confirmation requirement.
- The apply smoke `53191562963` separately produced 30 reports and 0 final approvals; Telegram transport and exchange execution were disabled. No external message or order was sent.
- Earlier pre-fix snapshot `53189465443` on prior code/document revision `544ca624` did queue one simulated BANANAUSDT LONG at Net R/R 1.52838. This is historical evidence only and must not be attributed to the current `bbd07c6` source baseline.
- Hosted Bybit workflow `53190608101` returned HTTP 403 and produced no market evidence; no mock data was substituted. Codespaces public-data runs succeeded.
- Remaining blockers: historical no-lookahead replay with fees/spread/slippage/funding; independent holdout metrics and forecast calibration; Entry Zone/SL/TP lifecycle and execution-delay validation; real Telegram delivery; long-duration 24/7 paper reliability; owner review of the preserved local Telegram log.
- This audit is not profitability certification or real-money launch approval.

## Current repository/Codespaces verification addendum — 2027-01-02

This verification addendum supersedes earlier repository-sync and test-status snapshots in this file. It does not silently replace dated historical evidence or alter active trading-policy requirements.

- Exact GitHub `main`, audit-reference and live Codespaces HEAD at this audit: `62a9c5703e9b554b46fc2c19fd2d8d8328b7f2ac`.
- Codespaces apply `53287639378`, sync-finalize `53287817019`, and full Codespaces audit `53287838661`: SUCCESS on the same HEAD.
- Audit: 102 safe workspace files; source hash comparison PASS; MISSING=0; DIFFERENT=0; tracked worktree CLEAN; 14 local-only runtime/data/config/log/runner-template files preserved.
- Documentation/format validation: 27 non-empty UTF-8 Markdown/TXT files; all 9 required MD/TXT pairs byte-identical; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[]. Python compileall and MAIN import passed.
- Regression groups: 84 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed. Total: 384 passed, 10 skipped, 14 subtests.
- Public Bybit dry-run `53287895416`: 3 cycles, 29 reports, 10 symbols, 6 directional candidates, 3 preliminary candidates, 3 prospective structural Entry Zones, 0 final-approved scenarios, 0 simulated Telegram queue insertions, 0 external Telegram messages, 0 exchange orders and 0 safety violations. Two distinct closed 5m timestamps were observed; temporal confirmation is NOT_REQUIRED_BY_POLICY.
- Historical no-lookahead replay, independent holdout calibration/performance, Entry Zone/SL/TP lifecycle validation, real Telegram delivery and long-duration 24/7 paper reliability remain outstanding. This technical audit is not profitability certification or real-money launch approval.
