# KRYPTOMAN AI — CURRENT ENTRY ZONE POLICY
Date: 01 January 2027
Authority: MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt

## Active timeframe policy
- Required main working frames: 1h, 30m, 15m and 5m.
- 4h and 2h are optional context only. They may add background information but cannot independently gate direction, Entry Zone, approval or Telegram release.
- 1m and 2m are completely excluded from active trading logic. They are not context, confluence, refinement, timing, confirmation or lifecycle inputs. They cannot affect direction, forecast, Entry Zone, entry reference, SL/TP, risk, filters, invalidation, signal queue, Telegram or position monitoring.

## Direction and scenario
- 1h: main trend, impulse and market structure.
- 30m: liquidity and key support/resistance.
- 15m: scenario structure and pullback context.
- 5m: entry reference, confirmed local swings and structural SL/TP refinement.
- Use validated data, BOS/CHoCH/MSS, structural support/resistance and confirmed 5m+ swings. Preserve all existing quality, technical-family, MTF, structural-conflict, freshness and risk gates.
- Do not require all main frames to have identical direction when a difference is a normal correction/pullback; assess structure and risk. Do not weaken filters to force more signals.

## Prospective Entry Zone
- Calculate a structurally justified future Entry Zone before price touches it.
- LONG zones use validated support and confirmed swing-low structure; SHORT zones use validated resistance and confirmed swing-high structure.
- Fibonacci is confluence only. ATR is volatility/width/noise context only; neither may create a standalone entry, stop or target.
- The zone is a planned entry reference, not a touch/retest/confirmation prerequisite. A valid approved scenario can be published while price is outside its zone.
- Recalculate or cancel stale scenarios from validated main-frame structure. Never publish a consumed or structurally invalid old zone as active.

## Signal release and Telegram
- Release final actionable LONG/SHORT only after the existing Data Validation, MTF, quality, structural, freshness, SL/TP, cost and Net R/R gates pass.
- The card includes symbol, side, Entry Zone, entry reference, SL, TP1-TP3 and concise structural rationale.
- A separate informational ENTRY_APPROACH notice is allowed only for an already approved scenario. It is not entry confirmation and cannot delay, block or modify LONG/SHORT.
- No NO TRADE, WATCH, DEVELOPING, EARLY MOVEMENT, minute diagnostics or internal scanner lifecycle messages.
- TP levels must be structural and not invented. TP2 Net R/R must be at least 1.5 after known costs/slippage/funding assumptions.

## Execution and safety
- User manually opens and manages positions.
- No exchange order execution, wallet/private account access, automatic closing, leverage setting or position sizing.
- No profitability, accuracy or zone-touch guarantee. Forecast probability and time horizon are not statistically calibrated.
- Before real-money launch, require historical no-lookahead replay with fees/slippage/funding and controlled real Telegram delivery validation.

## Current implementation addendum — 01.01.2027

This historical policy is superseded where it conflicts with the current MTF role split: direction is derived from weighted 1h/15m evidence with 15m as the scenario anchor; 30m provides liquidity/levels and structural-conflict checks; 5m provides execution/Entry Zone/SL/TP and five-family quality evidence, but is not a directional vote. 4h/2h remain optional context; 1m/2m remain excluded. Prospective zones still require validated structure, valid SL/TP, freshness and the unchanged cost/Net R/R gate. Current source and final Codespaces audit status are tracked in README.md and SPEC_COMPLIANCE_MATRIX.md. This addendum is not launch approval.

## Final same-HEAD verification — 01.01.2027

The active implementation and all synchronized files were audited on exact GitHub/Codespaces HEAD `622369228d7c20cf941e763e713125ffcaf53cff`. Full audit run `53169287346` passed: 98 safe files inventoried; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local runtime/data/config extras preserved; all 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8. Codespaces apply `53169048562`, sync finalize `53169261600`, and fresh Bybit dry-run `53169287269` succeeded. The dry-run covered 3 cycles × 10 symbols and passed pipeline invariants, but zero candidates passed the final pipeline gate; no Telegram messages or exchange orders were sent. This does not prove a live signal or profitability. Historical no-lookahead replay, forecast calibration, real Telegram end-to-end delivery and long-duration reliability remain outstanding; do not treat this historical policy document as production/real-money launch approval.

Current MTF role split: 1h/15m weighted directional scenario with 15m anchor; 30m liquidity/levels and structural-conflict checks; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes. 4h/2h are optional context; 1m/2m are excluded.
