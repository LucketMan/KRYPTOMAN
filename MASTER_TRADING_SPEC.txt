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
- 5m: execution reference, local confirmed swings, Entry Zone geometry and structural SL/TP refinement; it is not a directional vote.
- 4h/2h: optional background/context only. Their agreement raises confidence; neutral, unavailable or direction-only disagreement is not a veto. They cannot create a signal by themselves or replace main-frame quality, structure, risk or Data Validation.
Preserve existing main-frame MTF, 4-of-5 technical-family, Data Validation, BOS/CHoCH/MSS and genuine structural-conflict checks. Do not require all main frames to have identical direction when a difference is a normal correction/pullback; assess structure and risk rather than blindly vetoing.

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

Signal card must contain symbol, side, Entry Zone, entry reference, SL, TP1/TP2/TP3, concise structural rationale, key levels and expected scenario path. Telegram sends final actionable LONG/SHORT cards and a separate informational ENTRY_APPROACH notice for an already approved scenario. The notice reports proximity or zone arrival only; it is not an entry confirmation and cannot block, delay or modify a trading signal. No NO TRADE, WATCH, DEVELOPING, EARLY MOVEMENT, weak setup or internal diagnostics. Preserve deduplication, stale-scenario, conflicting-signal and fresh final-gate protections.

## 6. Invalidation
If validated main-frame (1h/30m/15m/5m) structure changes, recalculate or cancel the plan. 4h/2h provide additional context but do not automatically cancel it. Never keep publishing an old zone as active. Do not send an opposite signal without a confirmed structural basis. Minute data cannot invalidate, cancel or reverse a scenario.

## 7. Manual execution and safety
No exchange order execution, wallet/private account access, automatic position opening/closing, leverage setting or position sizing. User opens and manages the trade manually. Position protection uses validated post-entry primary MTF structure and user-confirmed position context, never minute warnings.

## 8. Architecture
Integrate into existing MAIN and current modules. No second scanner, parallel trading engine, or LLM-based trade decisions. Update Python, tests, README, MD/TXT and any JSON/JSONL config/spec files together. Historical documents must be clearly marked archival and must not contradict this current policy.

## 9. Required regression tests
1. LONG and SHORT approval work without 1m/2m fields.
2. Missing minute data cannot block, delay or cancel a valid MTF signal.
3. Minute fields cannot change direction, Entry Zone, zone width, SL/TP, risk, invalidation or Telegram status.
4. 1h/15m determine directional scenario; 30m provides liquidity/levels and structural-conflict checks; 5m provides execution/Entry Zone/SL/TP; 4h/2h are optional context only.
5. No minute-to-two-minute aggregation or minute lifecycle is active.
6. Final signal can pass MTF/structure/risk/fresh-price gates immediately; no later touch/candle requirement.
7. Structural Entry Zone exists before price touches it and uses validated MTF S/R or 5m+ swings.
8. Senior structure change causes recalculation/cancellation.
9. SL and TP are structure-grounded; no artificial targets; Net R/R and cost gates remain.
10. Telegram receives final actionable LONG/SHORT cards and separately gated informational ENTRY_APPROACH notices only for approved scenarios.
11. Dedupe, stale-scenario and opposite-signal protections remain.
12. Existing quality thresholds are not weakened.

## 10. Audit and launch status
A successful compile/test or Codespaces sync does not prove profitability, live Telegram delivery, forecast calibration, or 24/7 reliability. Report exact commit, changed files, test results and outstanding end-to-end/live-validation issues. Do not claim production readiness until actual signal creation, final gate, Telegram delivery simulation and repeated live-data dry runs are verified on the same SHA.


## 11. Краткое русское уточнение текущего правила

Направление сценария определяется взвешенным анализом 1h/15m, где 15m — опорный таймфрейм. 30m отвечает за ликвидность и уровни, 5m — за исполнение, Entry Zone и SL/TP; 30m и 5m сами по себе не задают направление. 4h и 2h — только дополнительный контекст. 1m и 2m полностью исключены: они не могут участвовать в прогнозе, направлении, Entry Zone, ширине зоны, SL/TP, риске, подтверждении, инвалидации, задержке или Telegram. Никаких минутных свечей, ожидания касания, ретеста или встречного импульса как обязательного условия нет.

Бот заранее оценивает вероятное основное движение и структурную коррекцию/откат, строит перспективную **лимитную Entry Zone** по подтверждённым уровням MTF S/R и swing-структуре 5m+, затем рассчитывает структурный Stop Loss, TP1, TP2 и TP3. Зона формируется до её касания; касание не требуется для публикации одобренного сценария. Не выдумывать цели и не ослаблять фильтры качества, Data Validation, MTF, структуры, риска и Net R/R.

Пользователь вручную открывает сделку. Telegram отправляет только финальный actionable LONG или SHORT с инструментом, направлением, Entry Zone, точкой входа, SL, TP1/TP2/TP3, кратким обоснованием и сценарием движения. Допускается отдельное информационное уведомление ENTRY_APPROACH только для уже одобренного сценария: цена приближается к зоне или вошла в неё. Оно не подтверждает вход, не является торговым сигналом и не может задерживать, блокировать или изменять LONG/SHORT. NO TRADE, WATCH, DEVELOPING, EARLY MOVEMENT и внутренние диагностические сообщения не отправлять. Основная структура 1h/30m/15m/5m изменяет, пересчитывает или отменяет сценарий; 4h/2h лишь дополняют контекст и не блокируют сами по себе; 1m/2m не могут влиять на сценарий. Вероятность и горизонт прогноза не статистически откалиброваны.

## Implementation alignment — 01.01.2027
The active MTF evaluator follows the role split above: weighted direction uses 1h and 15m; 30m contributes liquidity/structure conflict evidence; 5m contributes execution geometry and the five-family quality gate. 4h/2h remain optional context and 1m/2m remain excluded. Current trading-code revision: `b4222e6171f25471b2fb3250de1cd43907c6d328`; exact repository/Codespaces HEAD audited: `622369228d7c20cf941e763e713125ffcaf53cff`.

## Final verification snapshot — 01.01.2027

- Exact GitHub/Codespaces HEAD: `622369228d7c20cf941e763e713125ffcaf53cff`; live Codespaces HEAD matched exactly.
- Full Codespaces repository audit: run `53169287346` — success. 98 safe files inventoried; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local runtime/data/config extras preserved. All 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8.
- Codespaces apply: run `53169048562` — success. Compile/import, offline regressions, correction-entry/auxiliary tests and three-cycle public Bybit pipeline invariants passed. Codespaces Git sync finalize: run `53169261600` — success. Position risk/reversal regression: run `53169048501` — success (71 passed).
- Regression groups in the full audit: 83 passed/1 skipped/14 subtests; 90 passed; 136 passed/9 skipped; correction-entry/Telegram 66 passed. Audit summary: 375 passed, 10 skipped, 14 subtests.
- Fresh public Bybit dry-run: run `53169287269` — success; 3 cycles, 10 symbols, 30 reports. 4 directional candidates and 3 preliminary signal approvals were observed, but 0 passed the final pipeline gate. No Telegram messages or exchange orders were sent; both were disabled in dry-run.
- Active MTF roles: weighted direction from 1h/15m with 15m scenario anchor; 30m liquidity/levels and structural-conflict checks; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes; 4h/2h are optional context; 1m/2m are excluded.
- Historical no-lookahead replay, forecast calibration, actual Telegram end-to-end delivery and long-duration 24/7 reliability remain unverified. This audit is not proof of profitability and is not production/real-money launch approval.


## Current repository and Codespaces checkpoint — 01.01.2027

The active source snapshot checked in this checkpoint is `88da5a371c789e078dade77b258503ada06f3181`. Codespaces apply workflow run `53169654331` completed successfully against that exact SHA. Its steps passed: source synchronization, Python core compilation, offline regression suites, correction-entry/auxiliary regression suite, three-cycle public Bybit dry-run and conservative runner maintenance.

Exact test output from the apply run: core/offline suite `310 passed, 10 skipped, 14 subtests passed`; auxiliary `tests/` suite `71 passed`. These results establish passing automated checks for this snapshot, not absence of all possible defects.

The public Bybit dry-run covered 3 scan cycles, 30 reports and 11 symbols. It observed 14 directional candidates and 9 preliminary signal candidates, but **0 final-approved scenarios**, **0 Telegram queue entries**, **0 external Telegram messages** and **0 exchange orders**. Telegram and orders were disabled in dry-run. `temporal_gate_verified=false`; temporal observations and required observations were both zero, so temporal confirmation was not tested. The run validates repeated-scan pipeline invariants only, not profitability, live signal delivery or multi-scan temporal confirmation.

The repository documentation and code must be considered aligned only after the subsequent documentation-only commit has also passed the automatic Codespaces apply, finalize-sync and exact-HEAD full-audit workflows. Older SHA/run snapshots elsewhere in this document are historical evidence, not current verification. Do not describe the system as production-certified or authorize real-money launch from compile/tests/dry-run alone.
