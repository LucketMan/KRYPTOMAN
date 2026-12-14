# KRYPTOMAN

KRYPTOMAN is the new home for the adapted crypto-analysis agent and its dedicated Telegram bot.

## Project goals

- Port and adapt the existing trading-analysis engine after reviewing the complete source archive.
- Create a separate Telegram bot with its own token, configuration, access control, and state.
- Preserve useful signal analysis and position-monitoring workflows.
- Implement real Telegram inline-keyboard actions (not decorative buttons).
- Keep exchange execution disabled by default; signals and position tracking must not silently place orders.
- Keep secrets out of source control.

## Configuration

Runtime secrets belong in environment variables or deployment secrets, never in committed files. See `.env.example` once the source integration is prepared.

## Migration status

The repository was empty at bootstrap. The source project must be re-uploaded in this chat before code can be ported and its existing interfaces/tests can be verified.

See [docs/MIGRATION_PLAN.md](docs/MIGRATION_PLAN.md).
