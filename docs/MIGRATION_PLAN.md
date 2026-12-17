АКТУАЛЬНЫЙ НОРМАТИВНЫЙ СТАТУС — 17.12.2026
Контролирующий документ: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt.
Единственная торговая логика: 19-раздельная спецификация владельца KRYPTOMAN. Другие документы не вводят альтернативных правил и не ослабляют MTF, 4/5 families, структуру, риск, fees, TP/Net RR или lifecycle 1M.
Проверка родительского HEAD 295493019088d1a991fc62f7335a294305e3fcdd: Codespaces sync run #255 SUCCESS; 66 tracked files matched (0 missing/0 different); Python compile PASS; pytest 308 passed, 10 skipped, 14 subtests; import main PASS; master spec section/anchor audit PASS. Этот результат предшествует текущему документационному commit. Повторный sync/full audit нового HEAD обязателен.
Открытые release gates: live Telegram, fresh read-only Supabase/restart recovery, out-of-sample signal-quality evaluation, Order Book equivalence review, 24/7 soak. PR #54 Draft/unmerged; main unchanged. Старые статусные блоки ниже — только история, не текущие утверждения.

KRYPTOMAN IMPLEMENTATION AND VERIFICATION PLAN
Target deployment: repository LucketMan/KRYPTOMAN, Telegram @KRYPTOMAN_AI_bot, dedicated Supabase. Legacy KRYPTONITE remains untouched.

Controlling trading logic: see MASTER_TRADING_SPEC.md and byte-identical .txt. Keep the existing Python architecture and integrate impulse_forecast.py into MAIN/scenario/risk flow. No parallel engine. Preserve MTF, five-family 4/5, Participation flow-only, structural SL/TP, fees and Net R/R. Manual execution only.

Deployment order: synchronize exact feature HEAD to /workspaces/KRYPTOMAN; compile; run full pytest; run MAIN import; verify master spec equality/anchors; perform read-only Supabase check; controlled Telegram delivery; restart/recovery test; then long 24/7 soak and historical/out-of-sample evaluation. Preserve all user data and secrets.

