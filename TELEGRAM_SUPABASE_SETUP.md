АКТУАЛЬНЫЙ НОРМАТИВНЫЙ СТАТУС — 17.12.2026
Контролирующий документ: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt.
Единственная торговая логика: 19-раздельная спецификация владельца KRYPTOMAN. Другие документы не вводят альтернативных правил и не ослабляют MTF, 4/5 families, структуру, риск, fees, TP/Net RR или lifecycle 1M.
Проверка родительского HEAD 295493019088d1a991fc62f7335a294305e3fcdd: Codespaces sync run #255 SUCCESS; 66 tracked files matched (0 missing/0 different); Python compile PASS; pytest 308 passed, 10 skipped, 14 subtests; import main PASS; master spec section/anchor audit PASS. Этот результат предшествует текущему документационному commit. Повторный sync/full audit нового HEAD обязателен.
Открытые release gates: live Telegram, fresh read-only Supabase/restart recovery, out-of-sample signal-quality evaluation, Order Book equivalence review, 24/7 soak. PR #54 Draft/unmerged; main unchanged. Старые статусные блоки ниже — только история, не текущие утверждения.

KRYPTOMAN TELEGRAM AND SUPABASE OPERATIONS
Telegram bot: @KRYPTOMAN_AI_bot. Keep bot token, chat ID, Supabase credentials and all secrets in Codespaces/GitHub secret storage or private local environment files. Never commit or print secret values.

Telegram is an advisory interface only. Permitted lifecycle events are PREPARED ENTRY ZONE, one-shot ENTRY ZONE APPROACHING, LONG CONFIRMED, SHORT CONFIRMED and CANCELLED. User alone places orders and confirms an actual position entry. Supabase stores persistent memory/scenario state; current connectivity and restart recovery must be rechecked before release.

Use the exact secret names documented below in this file. Historical preflight results do not prove current credentials. Run only the read-only verification and controlled Telegram delivery checks; do not place orders.

