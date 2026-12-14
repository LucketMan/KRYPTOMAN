# KRYPTOMAN — implementation and verification matrix

| Requirement | Implementation / verification |
|---|---|
| Dedicated project identity | Runtime and repository use KRYPTOMAN; legacy agent repository remains untouched |
| Bybit USDT perpetuals | Public linear market-data endpoints in MAIN |
| Up to 10 symbols | Configured universe cap in MAIN |
| Eight timeframes | 1m / 5m / 15m / 30m / 1h / 2h / 4h / 1d |
| Unified per-symbol scenario | MAIN aggregates timeframe evidence into one scenario |
| Quality gate | Four of five independent technical evidence families plus temporal/structure checks |
| Mandatory temporal confirmation | 5m/15m/30m agreement and support from 1h or 4h; 1m timing-only, 1d context-only |
| LONG / SHORT / NO TRADE | Signal engine and strict approval gates |
| Order Book runtime | DISABLED by user choice; MAIN does not start its WebSocket collector or consume book data |
| Telegram source configuration | Dedicated KRYPTOMAN variables, private-chat validation, durable delivery and callback handlers |
| Telegram live identity | PASSED in latest GitHub Actions run: @KRYPTOMAN_AI_bot and configured private chat verified |
| Supabase memory | Local-first SQLite queue plus dedicated KRYPTOMAN PostgreSQL schema migration |
| Supabase live connection/schema | NOT VERIFIED: IPv4 Session Pooler is reachable; PostgreSQL rejects authentication for effective user `postgres`; correct URI username/password, then rerun schema checker |
| Manual position confirmation | COMPLIANT: after the user manually opens a trade and presses the inline button, Telegram asks only for the actual fill price; user controls size/leverage; monitoring starts after price confirmation |
| Runtime secrets | GitHub Actions secrets are separate from interactive Codespaces Secrets; both stores must be configured for their respective execution environments |
| Manual execution only | No private Bybit account access or exchange order placement |
| Offline tests | Latest Codespaces compile and offline regression test steps passed |
