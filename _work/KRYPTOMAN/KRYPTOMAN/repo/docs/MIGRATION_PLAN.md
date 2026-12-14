# KRYPTOMAN migration plan

## Target

Adapt the existing crypto agent into this repository without modifying the old bot or its repository.

## Work stages

1. **Source audit**
   - Inspect the complete archive and enumerate files, dependencies, entry points, callbacks, handlers, and tests.
   - Identify secrets, local databases, generated files, and missing modules.
2. **Architecture mapping**
   - Separate market data, analysis, risk, signal formatting, position monitoring, persistence, and Telegram transport.
   - Preserve validated trading logic where it is sound; document changes where behavior must change.
3. **Telegram bot**
   - Use a dedicated bot token supplied through deployment secrets.
   - Rebuild the command menu and inline keyboards from verified source behavior.
   - Ensure every callback is authorized, validated, idempotent where appropriate, and connected to a real handler.
4. **Integration**
   - Configure exchange/news providers through environment variables.
   - Keep order placement disabled unless separately and explicitly designed and approved.
5. **Verification**
   - Run the inherited test suite, add callback and authorization tests, and run static checks.
   - Document any tests that cannot run without external credentials.
6. **Deployment handoff**
   - Provide the exact environment-variable list and deployment instructions.
   - Never commit bot tokens, API keys, chat identifiers, or private database contents.

## Current status

- Repository inspected: `LucketMan/KRYPTOMAN`.
- Default branch: `main`.
- Repository was empty before this bootstrap.
- Source archive contents are not attached to this chat. Re-upload the complete ZIP here to begin the actual code migration.

## Safety and data handling

- Do not copy `.env`, tokens, API keys, personal chat data, or live database files into Git.
- Preserve the old bot and its deployment unchanged.
- Do not claim a Telegram button is functional until its callback path is implemented and tested.
