# KRYPTOMAN — implementation and verification matrix

| Requirement | Implementation / verification |
|---|---|
| Dedicated project identity | Repository branch and runtime branding use KRYPTOMAN; old agent repository is untouched |
| Bybit USDT perpetuals | Public linear market-data endpoints in MAIN |
| Up to 10 symbols | Configured universe cap in MAIN |
| Eight timeframes | 1m / 5m / 15m / 30m / 1h / 2h / 4h / 1d |
| Unified per-symbol scenario | MAIN aggregates timeframe evidence into one scenario |
| Quality gate | Four of five independent evidence families plus temporal/structure checks |
| LONG / SHORT / NO TRADE | Signal engine and strict approval gates |
| Order book secondary | ORDERBOOK is supplementary, not the primary directional source |
| Telegram | Dedicated @KRYPTOMAN_AI_bot variables, private-chat validation, durable delivery and callback handlers |
| Supabase memory | Local-first SQLite queue plus dedicated KRYPTOMAN PostgreSQL schema migration |
| Manual execution only | No private Bybit account access or exchange order placement |
| Offline tests | Automated CI workflow added; final result must be read from its Actions run |
| Live Telegram | Not yet certified until actual token/chat ID are configured and startup receipt is received |
| Live Supabase | Not yet certified until SQL migration is applied and read-only connection check passes |
