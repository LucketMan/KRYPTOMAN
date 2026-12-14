# KRYPTOMAN source audit — 14 December 2026

## Controlling specification

The controlling target is now **KRYPTONITE AI — MASTER TRADING LOGIC & SYSTEM REQUIREMENTS, dated 14 December 2026**, adapted to the separate KRYPTOMAN deployment. Earlier, more permissive MTF rules are superseded.

## Source areas reviewed

Tracked source includes MAIN, Telegram, memory, news, Order Book, risk, data validation, decisions, models, Fibonacci, microstructure, blockchain, whale tracking, Supabase migration, workflows and regression tests.

## Corrections applied on kryptoman/adaptation

- Restored strict MTF policy: 5m/15m/30m direction agreement; 1h or 4h support; two consecutive contiguous completed 5m candles; four of five independent technical families; opposing CHoCH vetoes on 30m/1h/2h/4h or jointly on 5m+15m. 1m and 1d remain context-only.
- Included 4h in the directional evidence aggregation and diagnostics.
- Ranked universe remains dynamic and now preflights fresh 5m/15m/30m history before admitting a contract.
- Removed the same-side open-position scenario suppression and the same-symbol registration restriction so multiple independent positions on one symbol can be tracked by separate IDs.
- Profit protection now activates after approximately +2% favorable underlying-price movement and uses peak net-profit giveback to warn; it does not move SL or execute orders.
- Structural entry is required; the previous ATR-only price-reference fallback is rejected.
- A fresh funding rate is required for a new scenario; fees, slippage and one funding interval are included in net geometry.
- Telegram signal card is shorter and shows the required trade geometry, family count, confluence score and 5m+15m+30m confirmation. The first button is **ОТСЛЕЖИВАТЬ СИГНАЛ**; it reveals **ОТКРЫЛ СДЕЛКУ**. Actual fill price remains required before monitoring starts.
- No private Bybit account access, automatic orders, position sizing or leverage recommendation.

## Order Book

The Order Book module is retained. The current MAIN deployment does not start its WebSocket collector or consume its score. This is a temporary integration hold, not a permanent removal or a claim that the user chose to disable Order Book. The exact bounded supplemental scoring policy must be compared with the legacy reference implementation the user intends to provide. Do not change or delete the module before that comparison.

## External integrations

- Telegram identity was previously verified by Actions for @KRYPTOMAN_AI_bot and the configured private destination.
- Supabase is not yet verified: the Session Pooler was reached over IPv4, but PostgreSQL rejected authentication for effective user `postgres`. The schema was not inspected; migration status remains unverified.
- News, blockchain and whale sources are context-only and must not become mandatory blockers for otherwise valid technical analysis.

## Verification status

The source changes above are committed to the adaptation branch. Current GitHub Actions compile/regression and Codespaces apply runs must finish successfully before these changes are considered verified. Historical/backtest quality and 24/7 soak testing are still outstanding. Do not call the bot production-ready based only on import/compile success.

## Runtime safety

The Codespaces apply workflow must preserve Runner credentials, local databases, ignored environment files and private user data. Never copy secrets or runner credentials into Git or artifacts.
