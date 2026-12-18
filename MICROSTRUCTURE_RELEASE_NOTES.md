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

# KRYPTOMAN — microstructure capabilities

- Bybit public recent-trade aggressor flow, signed volume delta and sampled CVD.
- CVD and volume delta are two views of one PARTICIPATION family, not separate votes.
- Keltner channel expansion contributes within VOLATILITY/LOCATION context.
- Confirmed liquidity sweeps and failed breakouts contribute within STRUCTURE.
- Volume Profile POC/VAH/VAL/HVN/LVN uses an OHLCV candle-range volume-distribution approximation (volume is allocated across each candle's Low–High range); it is not trade-level VPVR and remains context-only.
- Structural stop/target geometry retains noise buffers, minimum distances and net reward/risk checks.
- Order Book source code and WebSocket collector are active for the dynamically selected universe. Fresh, synchronized, symbol-matched depth imbalance is passed into bounded RISK context only; DECISIONS does not count it as a family or directional vote. The exact equivalence to the legacy scoring implementation still awaits comparison with the user's reference example. A missing/stale book cannot independently create LONG/SHORT or veto an otherwise valid technical setup.
- No private exchange endpoints or order execution.

ACTIVE MTF, ENTRY LIFECYCLE & FINAL PARTICIPATION POLICY — 2026-12-19
Universe admission requires fresh, valid, sufficient data for ALL six decision frames: 4h, 2h, 1h, 30m, 15m and 5m. Missing, stale, short or invalid data on any required frame blocks admission before analysis. This is mandatory data coverage, not a requirement that every frame point in the same direction. The 5m/15m pair establishes the working scalp direction and five-family vote; 30m controls local structure and reversal risk; 1h/2h/4h provide senior regime/risk evidence. Confirmed opposing senior BOS/MSS/CHoCH, opposing STRUCTURE plus at least 4/5 opposing technical families on one senior frame, or a majority of opposing available senior directions blocks unless the confirmed structural-reversal exception passes (aligned 5m+15m STRUCTURE plus candidate-direction CHoCH on 30m and at least one senior frame). A single directional disagreement alone is context. The 1m frame is exclusively pullback/entry timing and never sets global direction; 1d is optional background only. No two-closed-5m-candle waiting rule is implied.

A final signal also requires the persisted 1m forecast lifecycle to reach CONFIRMED after the Entry Zone approach/touch, exhaustion or rejection, and a subsequent directional break. A PREPARED forecast alone is never sufficient to release Telegram. The lifecycle confirmation must still pass fresh final 5m/MTF, structure, live-price, Entry Zone, SL/TP and Net R/R revalidation immediately before Telegram.

The final pre-Telegram market gate blocks a candidate when BOTH primary participation diagnostics (5m and 15m) are explicitly CONFIRMED in the direction opposite to the candidate. A single opposing frame or an AVAILABLE_NEUTRAL frame does not trigger this two-frame veto. This gate is independent of the 4-of-5 family vote and cannot be bypassed by an earlier approved scenario. Telegram receives no signal when this veto fires.
