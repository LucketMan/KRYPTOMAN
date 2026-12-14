# KRYPTOMAN source audit — 14 December 2026

## Controlling specification

The controlling target is **KRYPTONITE AI — MASTER TRADING LOGIC & SYSTEM REQUIREMENTS, dated 14 December 2026**, adapted to the separate KRYPTOMAN deployment. Earlier, more permissive MTF rules are superseded.

## Source areas reviewed

Tracked source includes MAIN, Telegram, memory, news, Order Book, risk, data validation, decisions, models, Fibonacci, microstructure, blockchain, whale tracking, Supabase migration, workflows and regression tests.

## Corrections applied on kryptoman/adaptation

- Strict MTF policy: 5m/15m/30m directional agreement; 1h or 4h support; two consecutive contiguous completed 5m candles; four of five independent technical families; opposing CHoCH vetoes on 30m/1h/2h/4h or jointly on 5m+15m. 1m and 1d remain context-only.
- 4h is included in directional evidence aggregation and diagnostics.
- Dynamic universe preflights fresh 5m/15m/30m history before admitting a contract.
- Same-side open-position scenario suppression and same-symbol registration restriction were removed so multiple independent positions on one symbol can be tracked by separate IDs.
- Profit protection starts after approximately +2% favorable underlying-price movement, records maximum favorable price (highest for LONG / lowest for SHORT), and warns only when a material net giveback coincides with an independently detected technical threat. It never moves SL or executes orders.
- Structural entry is required; the ATR-only price-reference fallback is rejected.
- Fresh funding is required for a new scenario; fees, slippage and one funding interval are included in net geometry.
- Telegram signal card is concise and shows trade geometry, family count, confluence score and 5m+15m+30m confirmation. First button is **ОТСЛЕЖИВАТЬ СИГНАЛ**; it reveals **ОТКРЫЛ СДЕЛКУ**. Actual fill price remains required before monitoring starts.
- Entry approach/confirmation/missed/expiry notifications are short and avoid repeating volatile levels.
- No private Bybit account access, automatic orders, position sizing or leverage recommendation.

## Order Book

The Order Book module is retained. The active MAIN path currently does not start its WebSocket collector or consume book data while its bounded supplemental scoring is awaiting comparison with the user's legacy reference. This is a temporary integration hold, not a permanent removal or a claim that the user chose to disable Order Book. The exact legacy scoring integration must be compared with the reference implementation the user intends to provide. Do not change or delete the module before that comparison.

## External integrations

- Telegram identity was previously verified by Actions for @KRYPTOMAN_AI_bot and the configured private destination.
- Supabase is not yet verified: the Session Pooler was reached over IPv4, but PostgreSQL rejected authentication for effective user `postgres`. The schema was not inspected; migration status remains unverified.
- News, blockchain and whale sources are context-only and must not become mandatory blockers for otherwise valid technical analysis.

## Verification status

- Latest offline verification: **PASS** — Python compile succeeded; **201 tests passed, 10 skipped** on the adaptation branch.
- The latest Codespaces apply workflow is still queued on the self-hosted Runner. Therefore do not assume `/workspaces/KRYPTOMAN` has received the latest branch files until that workflow reports success.
- Historical/backtest quality and 24/7 soak testing remain outstanding. Do not call the bot production-ready based only on import/compile and offline tests.

## Runtime safety

The Codespaces apply workflow must preserve Runner credentials, local databases, ignored environment files and private user data. Never copy secrets or runner credentials into Git or artifacts.
