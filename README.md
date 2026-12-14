# KRYPTOMAN

KRYPTOMAN is the new home for the adapted crypto-analysis agent and its dedicated Telegram bot.

## Project goals

- Port and adapt the existing KRYPTONITE analytical engine after auditing the uploaded source archive.
- Use a separate Telegram bot: [@KRYPTOMAN_AI_bot](https://t.me/KRYPTOMAN_AI_bot).
- Keep its token, owner access list, runtime process, database, and deployment independent from the legacy bot.
- Preserve useful signal-analysis and manual position-monitoring workflows.
- Implement real Telegram commands and inline-keyboard actions, with tests for their callbacks.
- Keep exchange order placement disabled by default.
- Keep secrets, private databases, and runtime state out of source control.

## Source audit

The uploaded archive `KRYPTONITE_AI_FULL_2026-12-14(1).zip` is available for migration review. It contains the 15 runtime Python modules named in the source README, test modules, documentation, SQLite databases, runtime state, and cached bytecode. Only reviewed source, tests, and safe documentation/configuration will be considered for migration. Private databases, runtime state, caches, and credentials must not be copied into this repository.

## Configuration

Runtime secrets belong in environment variables or deployment secrets, never in committed files. The dedicated bot setup is documented in [docs/TELEGRAM_SETUP.md](docs/TELEGRAM_SETUP.md).

## Migration status

Bootstrap repository created. Source archive audit and selective migration are in progress. The Telegram bot username is recorded, but its token, owner ID, deployment, and live interaction have not yet been configured or verified.

See [docs/MIGRATION_PLAN.md](docs/MIGRATION_PLAN.md).
