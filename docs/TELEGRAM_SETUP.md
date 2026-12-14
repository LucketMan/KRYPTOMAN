# KRYPTOMAN Telegram bot setup

## Dedicated bot identity

- Bot username: @KRYPTOMAN_AI_bot
- Telegram link: https://t.me/KRYPTOMAN_AI_bot
- The owner supplied their numeric Telegram user ID in chat. Configure that value privately as described below; do not commit it to this public repository.
- This bot is separate from the legacy KRYPTONITE bot. Never reuse the legacy bot token, webhook, polling process, database, or runtime configuration.

## Required environment

Set these values in the KRYPTOMAN deployment environment only:

- `TELEGRAM_BOT_TOKEN`: fresh token issued by @BotFather specifically for @KRYPTOMAN_AI_bot.
- `TELEGRAM_CHAT_ID`: the owner's numeric private chat ID.
- `TELEGRAM_ALLOWED_USER_IDS`: the same owner ID (comma-separated list supported by the source Telegram module).
- `TELEGRAM_STATE_DB`: a dedicated persistent SQLite path for KRYPTOMAN, not a legacy database.
- `TELEGRAM_POLLING=true`: enable the dedicated bot's update polling after deployment.

Never put the real token or owner ID in source code, commits, issues, logs, or chat messages. The token must never be reused from the legacy bot.

## One-time setup

1. Open https://t.me/KRYPTOMAN_AI_bot in Telegram and press **Start**.
2. Obtain the numeric Telegram user ID for the owner using a trusted method; it has been provided for this project and should be entered only in the private deployment environment.
3. Create a fresh token for @KRYPTOMAN_AI_bot with @BotFather. Store it only as the deployment secret `TELEGRAM_BOT_TOKEN`.
4. Configure the owner ID privately in both `TELEGRAM_CHAT_ID` and `TELEGRAM_ALLOWED_USER_IDS`.
5. Start only the KRYPTOMAN service with its own token, environment, process/container, and persistent storage.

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

The username and owner authorization requirement are recorded. The owner ID was supplied but is intentionally not stored in this public repository. The fresh bot token, private environment values, runtime deployment, and live Telegram interaction have not yet been configured or verified.
