# KRYPTOMAN implementation and verification

## Target

Maintain a fully separate KRYPTOMAN deployment: repository `LucketMan/KRYPTOMAN`, Telegram bot `@KRYPTOMAN_AI_bot`, and its own Supabase project. The legacy KRYPTONITE agent and repository must remain untouched.

## Integrated components

The runtime is Python-only and uses public Bybit USDT linear perpetual market data. It combines market data validation, multi-timeframe decisions, structural risk, news, order book, microstructure, optional blockchain/whale context, durable local memory and Telegram delivery.

## External configuration

- Telegram: `KRYPTOMAN_TELEGRAM_BOT_TOKEN`, `KRYPTOMAN_TELEGRAM_CHAT_ID`, optional `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS`.
- Supabase: `KRYPTOMAN_SUPABASE_DB_URL`.
- Secrets must be configured in Codespaces/GitHub secret storage; never commit them or send them in chat.
- Apply `supabase/migrations/0001_kryptoman_memory.sql` to the KRYPTOMAN database before remote memory sync.

## Signal and execution boundaries

- Up to 10 Bybit USDT linear perpetual contracts.
- Eight frames: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d.
- One combined scenario per symbol; at least four of five independent evidence families must agree.
- Order book and external context remain secondary.
- LONG/SHORT only after all quality gates; otherwise NO TRADE.
- No private exchange account access and no order execution. User opens/closes trades manually.

## Verification gates

1. Python compilation and complete offline test suite.
2. Component self-tests for memory, Telegram, news, risk and order book.
3. Supabase connectivity and schema verification against the dedicated project.
4. Telegram token/chat identity verification and a startup delivery receipt to the private owner chat.
5. Start `main.py` only after all required secrets are present and checks pass.

## Current handoff rule

A repository branch update does not automatically modify an already-open Codespace working tree. After the adaptation branch is verified, synchronize that branch into `/workspaces/KRYPTOMAN` using Git in Codespaces, then run the checks there. Never delete runner credentials or local user data as part of source cleanup.
