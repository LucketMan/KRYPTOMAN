АКТУАЛЬНЫЙ НОРМАТИВНЫЙ СТАТУС — 17.12.2026
Контролирующий документ: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt.
Единственная торговая логика: 19-раздельная спецификация владельца KRYPTOMAN. Другие документы не вводят альтернативных правил и не ослабляют MTF, 4/5 families, структуру, риск, fees, TP/Net RR или lifecycle 1M.
Проверка родительского HEAD 295493019088d1a991fc62f7335a294305e3fcdd: Codespaces sync run #255 SUCCESS; 66 tracked files matched (0 missing/0 different); Python compile PASS; pytest 308 passed, 10 skipped, 14 subtests; import main PASS; master spec section/anchor audit PASS. Этот результат предшествует текущему документационному commit. Повторный sync/full audit нового HEAD обязателен.
Открытые release gates: live Telegram, fresh read-only Supabase/restart recovery, out-of-sample signal-quality evaluation, Order Book equivalence review, 24/7 soak. PR #54 Draft/unmerged; main unchanged. Старые статусные блоки ниже — только история, не текущие утверждения.

KRYPTOMAN RUNNER STORAGE MAINTENANCE
Purpose: prevent obsolete runner workspaces and regenerable caches from accumulating without damaging project data.

Protected: active /workspaces/KRYPTOMAN source and .git, .env/secrets/credentials, Runner registration/configuration, Supabase/database data, temporary operator log, logs/, artifacts/, runtime state JSON, SQLite, news archive, virtual environments, Runner installation and _tool cache. Never run broad git clean or rm -rf against the project or Runner root. Delete only verified disposable caches and stale inactive workspace/log residue under the existing maintenance script policy.

The verified run #255 removed 0 bytes and preserved user data. Check each future maintenance log; successful cleanup says nothing about trading correctness.

