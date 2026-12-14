# KRYPTOMAN Telegram bot setup

## Dedicated bot identity

- Bot username: @KRYPTOMAN_AI_bot
- Telegram link: https://t.me/KRYPTOMAN_AI_bot
- This bot is separate from the legacy KRYPTONITE bot. Never reuse the legacy bot token, webhook, polling process, database, or runtime configuration.

## One-time setup

1. Open https://t.me/KRYPTOMAN_AI_bot in Telegram and press **Start**.
2. Send `/start` once the bot runtime has been deployed with its own token. Until then, Telegram may show that the bot cannot respond.
3. Obtain the numeric Telegram user ID for the owner using a trusted method; configure it as `TELEGRAM_ALLOWED_USER_ID`. Do not use a username as an authorization boundary.
4. Create a fresh token for @KRYPTOMAN_AI_bot with @BotFather. Store it only as the deployment secret `TELEGRAM_BOT_TOKEN`. Never commit it or paste it into source files, issues, or chat.
5. Configure a dedicated persistent state database path for KRYPTOMAN. Do not point it at any legacy KRYPTONITE database.
6. Start only the KRYPTOMAN service with its own process/container and environment.

## Required isolation

- Separate bot token and Telegram API identity.
- Separate process/service and deployment secrets.
- Separate database and runtime state.
- Separate Bybit credentials, initially read-only if exchange data credentials are required.
- Do not change, stop, restart, or call Telegram API methods for the legacy bot.

## Safety defaults

- Exchange order placement, amendment, and cancellation remain disabled.
- A signal or entry-zone touch does not create an open position.
- Position monitoring starts only after the authorized user confirms a manually opened trade and supplies the actual fill price.
- Stop/resume monitoring controls monitoring only; they do not close or open exchange positions.

## Current status

The username is reserved by the project configuration. The bot token, owner user ID, runtime deployment, and live Telegram interaction have not yet been configured or verified.
