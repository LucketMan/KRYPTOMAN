# KRYPTOMAN — SIGNAL ACCURACY UPGRADE SPECIFICATION
Version: 1.0
Status: Governing upgrade specification; partially implemented on feat/fibonacci-entry-forecast-upgrade. The deterministic 1m forecast lifecycle and optional Fibonacci confluence/extension diagnostics are present in code and covered by focused tests. Market-regime classifier, calibrated quality score, robust impulse-quality/fakeout feature set and historical out-of-sample validation remain incomplete or unverified. This document distinguishes requirements from implemented behavior; do not infer profitability.
Scope: Improve signal quality and preplanned entry prices within the existing engine. No parallel signal engine.

## 1. Non-negotiable safety and architecture
- Analysis-only agent for Bybit USDT Perpetuals. No exchange order execution, wallet access, auto-open/close/modify, or leverage/position-size selection.
- Python deterministic decision logic; no LLM in trade decisions.
- Existing lifecycle remains: 1m impulse forecast -> prepared entry zone -> zone touch -> impulse exhaustion -> closed-candle pullback confirmation -> all gates -> confirmed LONG/SHORT.
- 1m may forecast the counter-impulse and time entry; it must not independently choose trade direction.
- 5m is the primary scalp structure; 15m confirms. Two consecutive CLOSED 5m candles required for final direction confirmation. 30m structural risk control; 1h context; 2h/4h broad context, not automatic direction veto.
- Missing, stale, malformed, contradictory or insufficient data means WAIT/invalid scenario, never positive confirmation.
- Telegram only: PREPARED ENTRY ZONE, one-time ENTRY ZONE APPROACHING, LONG CONFIRMED, SHORT CONFIRMED, and CANCELLED only for a previously announced zone. No NO TRADE, raw 1m warnings, weak/developing signals, or duplicates.

## 2. Fibonacci — role and limitations
Fibonacci retracement/extension is a location and confluence tool only, never a direction trigger, standalone entry, mandatory confirmation, or guaranteed reversal level.
Research is mixed: an empirical study across DJIA, NASDAQ and DAX found Fibonacci zones did not statistically outperform comparable non-Fibonacci zones; a 2022 study of energy crypto/stocks reported mixed, asset- and period-dependent results and low Sharpe values. Therefore Fibonacci must be optional and independently validated on KRYPTOMAN's own out-of-sample data.

### Retracement levels
- Track 0.382, 0.500, 0.618 as candidate pullback references; 0.786 only as a deep-correction/invalidation context.
- Build levels from a confirmed, meaningful impulse swing, not arbitrary local extrema.
- Swings must be algorithmically defined, confirmed only after subsequent closed candles, and timestamped to avoid look-ahead bias.
- Directional anchors: impulse low-to-high for bullish leg; high-to-low for bearish leg.
- Convert single lines into ATR/volatility-scaled price zones. Never treat a touch as a bounce.
- A Fibonacci zone gains relevance only when independently overlapping a confirmed structure level, VWAP/value area, prior breakout/retest, or liquidity/volume evidence. Avoid counting multiple correlated indicators as multiple independent confirmations.
- If swing anchors are ambiguous, stale, too small relative to noise, or not confirmed, mark Fibonacci unavailable and continue without it.

### Extensions / targets
- 1.272 and 1.618 may be displayed as secondary projected targets only after a confirmed swing and continuation structure.
- Structural liquidity, support/resistance, measured move and available room take precedence.
- Do not force TP to Fibonacci extension if it conflicts with nearer opposing structure, costs, or required net R/R.
- No arbitrary fixed-percent TP. Existing structural TP1/TP2/TP3 and Net TP2 R/R >= 1.50 after costs remain mandatory.

## 3. Signal-quality additions
### A. Market regime classifier
Classify from closed candles and robust normalized features into:
- directional trend;
- range/chop;
- volatility compression;
- volatility expansion/impulse;
- disorder/event shock or unreliable market.
Use ADX/DI, EMA slope/separation, ATR percentile/ATR expansion, efficiency ratio or equivalent price-path efficiency, and range/structure tests. These features are candidates, not an unvalidated indicator vote.
In range/chop, require stronger structure and more conservative target room; in disorder/shock, suppress new setups until data and spread stabilize. Regime classification cannot override mandatory structure/MTF gates.

### B. Impulse quality
Measure:
- candle body and close location normalized by ATR;
- directional displacement across a short closed-candle window;
- follow-through vs immediate retracement;
- relative volume and trade/volume participation where valid;
- momentum acceleration/deceleration;
- whether impulse has already consumed most of the available target room.
Reject late/chased entries where the move is extended and expected reward is no longer adequate.

### C. False-breakout / acceptance filter
For a candidate structure break:
- distinguish wick-only penetration from closed-candle break;
- evaluate close distance beyond level relative to ATR;
- require follow-through or a controlled retest/acceptance, not necessarily a volume spike;
- detect close back inside the prior range and failed retest;
- reject if the breakout immediately faces a strong opposing zone or lacks net target room.
Do not require every breakout to have unusually high volume; volume is context and can be missing or distorted.

### D. Pullback and entry-price preparation
- Before the predicted impulse completes, calculate a PREPARED ENTRY ZONE with low/high bounds, reference price, expected path, expiration and invalidation.
- Zone candidates may combine confirmed structure, retracement depth, ATR-scaled pullback bands, VWAP/value area, prior breakout retest and nearby liquidity.
- For LONG, prepare a zone after forecasted downward counter-impulse; for SHORT, after forecasted upward counter-impulse.
- Notify early once, without claiming final confirmation. Recalculate only on material structural change; avoid repeated alerts.
- On zone touch, wait for counter-impulse exhaustion and a subsequent closed-candle reversal/pullback confirmation. No entry just because price reached Fibonacci or zone.
- Cancel on structural invalidation, opposite confirmed 5m/15m direction, zone expiry, excessive spread/slippage, or loss of minimum net R/R/target room.
- Final message must include entry zone and a clearly marked trigger/reference price; distinguish planned zone from actual market price, never imply execution.

### E. Entry quality score (diagnostic, not gate replacement)
Provide an internal 0–100 score with separately logged contributions:
- 5m/15m agreement and structure;
- 30m context;
- impulse/pullback quality;
- regime suitability;
- target room and structural TP;
- liquidity/spread/slippage;
- net R/R after estimated costs;
- independent confluence.
Use score thresholds only after calibration. Hard gates always win: a high score cannot bypass failed confirmation, missing data, invalid structure, or Net R/R requirement. Do not send score-only/weak signals to Telegram.

### F. Costs and execution realism
Estimate current applicable maker/taker fees, expected entry/exit slippage, spread and funding exposure. User/account fee tier may differ; use configurable actual rate and conservative fallback. Compute net R/R and target feasibility after costs. Do not assume limit order always receives maker fee or fills at planned price.

## 4. Existing indicator families — keep lean, reduce duplication
- TREND: EMA20/50/200, EMA slope/separation, Supertrend, ADX/DI — use for regime/structure context, not independent votes for each.
- MOMENTUM: RSI, MACD, Stochastic — avoid triple-counting; select a small validated subset or derive one momentum state.
- VOLATILITY/LOCATION: ATR, Bollinger, VWAP — ATR normalizes distances/regime; VWAP and bands are location/context, not direction by themselves.
- STRUCTURE: HH/HL/LH/LL, BOS, CHoCH/MSS, confirmed S/R — highest-priority price evidence; prevent repaint/look-ahead.
- PARTICIPATION: relative volume, buyer/seller activity, order book — supporting context only; book snapshots can spoof/vanish and must not drive direction alone.
- Fibonacci: optional location/confluence layer, not a separate family vote.
- OI/funding/news/blockchain/whale flows: context/risk flags only; no standalone direction driver.
- Keep existing minimum family coverage rules unless a controlled test demonstrates a better rule. Missing family data is not a positive vote.

## 5. Target, stop and invalidation
- SL beyond a real structural invalidation point with a volatility/noise buffer; not arbitrarily tight.
- TP1/TP2/TP3 based on opposing structure/liquidity and realistic available room.
- Existing approximate TP guide levels 0.30%, 0.50%, 1.00% are only feasibility references, not forced targets.
- Net TP2 R/R >= 1.50 after fees and slippage.
- No signal if target room is consumed, TP1 is structurally blocked, or stop/target geometry is invalid.
- Never mark TP reached unless observed market price actually touched the level; no R-multiple proxy or candle assumption that fabricates a fill.

## 6. Testing and acceptance criteria
Implement behind existing functions/configuration, not a second engine. Add unit/regression tests for:
- confirmed swing and Fibonacci anchor timing; no repaint/look-ahead;
- ambiguous/invalid swing -> Fibonacci unavailable;
- zone touch alone cannot produce confirmed signal;
- failed breakout and close back inside range rejected;
- 1m direction-only signal rejected;
- closed 5m/15m/30m requirements and opposing structure;
- stale/missing market data, spread widening, cost and net R/R;
- no duplicate/opposite active zone per contract;
- TP only on actual level touch;
- Telegram event allowlist and one-time lifecycle notifications;
- structural TP overrides extension if closer opposing level;
- score cannot bypass hard gates.

Evaluate with chronological walk-forward/out-of-sample tests, fees, funding, spread and conservative slippage; avoid random shuffle of time series. Compare baseline vs each feature separately and combined. Report sample size, win rate, expectancy, profit factor, max drawdown, MFE/MAE, TP1-before-SL rate, missed opportunities, signals per market regime and per symbol. Include parameter sensitivity and multiple-market-period checks to detect overfitting. Do not claim improved accuracy until test results support it.

## 7. Rollout
1. Implement instrumentation and deterministic feature outputs.
2. Run offline historical replay with no Telegram alerts.
3. Compare baseline and upgraded logic out-of-sample.
4. Shadow mode: generate internal candidate signals, compare live outcomes; no trading.
5. Enable only approved Telegram lifecycle events after regression and runtime checks.
6. Keep rollback path and feature flags; never auto-relax thresholds.

## 8. Sources and evidence notes
- Tsinaslanidis, Guijarro & Voukelatos, “Automatic identification and evaluation of Fibonacci retracements: Empirical evidence from three equity markets,” Expert Systems with Applications (2022). Findings: Fibonacci and non-Fibonacci zones did not differ statistically; no standalone edge demonstrated. DOI: 10.1016/j.eswa.2021.115893.
- Gurrib, “Technical Analysis, Energy Cryptos and Energy Equity Markets” (2022). Results varied between energy stocks and crypto assets; reported weak risk-adjusted/per-trade metrics and no consistent benefit from adding price crossover.
- Bybit official fee/help-center material: fees depend on product, account/VIP/region; base perpetual fees and funding can materially affect short-horizon expectancy. Runtime must use actual configured account rates rather than hardcoded universal assumptions.
- These papers are not direct validation of KRYPTOMAN or every crypto market; local out-of-sample testing is mandatory.


## Fibonacci entry-forecast implementation amendment — 17 December 2026
Fibonacci is integrated into the existing 1m forecast as an OPTIONAL confluence refinement, not as a direction vote or standalone target. Retracement candidates 0.382/0.500/0.618/0.786 are derived from supplied confirmed swing anchors only when the swing range is valid relative to ATR. A candidate may refine an already selected structural/liquidity target only when it is on the expected counter-impulse side and within 0.30 ATR of that target. The refined reference is a blend of the structure target and Fibonacci level; structure remains the primary anchor. No eligible confirmed swing or no nearby confluence means the original structural forecast remains unchanged and Fibonacci is marked unavailable/not used. Forecast output records all candidate levels, selected ratio/price and whether confluence was applied. Zone touch remains non-confirming; the existing later closed-candle pullback and full MTF/risk gates still control final LONG/SHORT.

This amendment is a code-level integration under test on branch `feat/fibonacci-entry-forecast-upgrade`; it is not evidence of improved win rate or profitability. Validate with unit/regression tests, chronological out-of-sample replay, fees/slippage and live shadow mode before enabling as production behavior.


Fibonacci Extension context levels 1.272 and 1.618 are also exposed by the existing forecast when confirmed swing anchors and ATR validity checks are available. They are diagnostic potential objective/context references only: they cannot create a trade direction, forecast target, TP, or signal on their own. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE now carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted rather than presented as a signal. Extension values are explicitly context-only; structure and mandatory pullback/MTF/risk validation remain authoritative.