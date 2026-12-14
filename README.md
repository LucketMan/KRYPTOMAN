# KRYPTONITE AI — 3.2.36

Deterministic Python-only analytical assistant for Bybit USDT Perpetual markets. It scans up to 10 suitable contracts and sends manual LONG/SHORT scenarios to Telegram. It does not place, amend or close exchange orders and does not read private account balances or positions.

## Runtime modules
The 15 runtime modules are: main.py, adapter.py, blockchain.py, data_validator.py, decisions.py, emergency_risk.py, fibonacci.py, memory.py, microstructure.py, models.py, news.py, orderbook.py, risk.py, telegram.py and whales.py.

## Market and decision contract
- Eight configured timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d.
- 1m detects early momentum changes, micro-reversals, volume/impulse events and market-structure shifts. EARLY WARNING / DEVELOPING REVERSAL events are sent as dedicated Telegram warnings, not as approved trade entries.
- 5m is the main entry frame; 15m confirms impulse; 30m is mandatory structure confirmation; at least 1h or 4h must support direction; 2h adds context. 1m is timing-only and 1d is context-only (neither votes).
- One coherent combined scenario per symbol; at least 4 of 5 independent technical evidence families must align, and each family must confirm on at least two intraday timeframes.
- 5m/15m/30m directions must agree. Opposing CHoCH on 30m/1h/2h/4h, or on both 5m and 15m, blocks a new scenario.
- TP1 >= 0.30%; TP2 >= 0.50%; TP3 >= 1.00%. Structural targets only, positive net reward after costs, TP2 net R/R >= 1.50; floors rechecked after tick rounding. Otherwise NO TRADE.
- Net reward/risk must be at least 1.50 after fees, slippage and funding.
- Orderbook is secondary confirmation only; blockchain, news, whales and derivatives are supporting context.

## Microstructure
- Public Bybit aggressor trade-flow delta and sampled CVD form one participation family and are attached to 5m only.
- Keltner channel expansion joins Bollinger/VWAP in volatility/location.
- Liquidity sweep and failed-breakout detection join BOS/CHoCH/S/R in market structure.
- Volume Profile POC/VAH/VAL/HVN/LVN uses an explicitly labelled OHLCV typical-price approximation, not trade-level VPVR.

## Manual position lifecycle and Telegram
A signal or entry-zone touch is not an opened position. The user manually opens every trade. Pressing the position-confirmation action starts a prompt for the actual fill price; the price can be sent as the next plain numeric message, without replying to the original signal. Only then is a separate Position ID registered and monitoring enabled.
Telegram scenario cards are compact: symbol/direction, entry, SL, TP1–TP3, net R/R, potential net result, concise rationale and Scenario ID. Routine PnL and developing-warning noise is kept out of Telegram. A confirmed opposite scenario tells the user to close the previous position manually and presents the new scenario; no order is executed automatically.

## Validation
Local offline patch validation: Python compilation passed; pytest 204 passed; unittest discovery 198 passed; NEWS self-tests 41/41 passed. This does not certify live Bybit/Telegram delivery or a long-duration soak. The patch is not yet installed in Codespaces.
See FULL_AUDIT_REPORT.md, RELEASE_AUDIT.md, RELEASE_MANIFEST.md, SPEC_COMPLIANCE_MATRIX.md and MASTER_TRADING_LOGIC_COMPLIANCE.md.


## NEWS performance diagnostics 4.1.3
NEWS 4.1.3 applies bounded Stack Exchange collection, Google News consent circuit-breaking/caching, and background refresh in MAIN. The patch targets the causes observed in the live 507.30s cycle without weakening the 50% full-text quality gate or reclassifying snippets; live improvement remains unverified until the next runtime cycle.

## MAIN 3.2.36 — structural target horizon correction
The former 8x-ATR maximum distance could make the mandatory TP floors unreachable in low-volatility markets (ATR%=0.03% limited targets to 0.24%, below the former TP1>0.50% floor). MAIN searches confirmed opposing S/R pivots, swing pivots and typed Fibonacci extensions within max(8x ATR, 2% of entry); the 2% minimum search window prevents low-ATR truncation while retaining a bounded structural horizon. Structural-only targets must still pass positive net reward after fees/slippage/funding, TP1>=0.30%, TP2>=0.50%, TP3>=1.00%, TP2 net R/R>=1.50, tick-rounded revalidation, and late-entry/invalidation checks. The 4/5 MTF and Net R/R quality gates were not relaxed; no synthetic ATR target was added. The TP minimums were changed only by the explicit user policy update. A low-volatility regression test covers the failure mode.
