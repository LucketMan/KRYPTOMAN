АКТУАЛЬНЫЙ НОРМАТИВНЫЙ СТАТУС — 17.12.2026
Контролирующий документ: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt.
Единственная торговая логика: 19-раздельная спецификация владельца KRYPTOMAN. Другие документы не вводят альтернативных правил и не ослабляют MTF, 4/5 families, структуру, риск, fees, TP/Net RR или lifecycle 1M.
Проверка родительского HEAD 295493019088d1a991fc62f7335a294305e3fcdd: Codespaces sync run #255 SUCCESS; 66 tracked files matched (0 missing/0 different); Python compile PASS; pytest 308 passed, 10 skipped, 14 subtests; import main PASS; master spec section/anchor audit PASS. Этот результат предшествует текущему документационному commit. Повторный sync/full audit нового HEAD обязателен.
Открытые release gates: live Telegram, fresh read-only Supabase/restart recovery, out-of-sample signal-quality evaluation, Order Book equivalence review, 24/7 soak. PR #54 Draft/unmerged; main unchanged. Старые статусные блоки ниже — только история, не текущие утверждения.

PROJECT OVERVIEW
KRYPTOMAN AI is a deterministic Python analytical agent for Bybit USDT Perpetual. It runs the existing MAIN pipeline, uses a 1m impulse forecast → prepared opposite entry zone → pullback confirmation lifecycle, preserves senior MTF and five-family gates, sends only approved Telegram events, and monitors only user-confirmed positions. No exchange order execution, wallet access, automatic sizing/leverage, or automatic position closing.

The controlling requirements are in MASTER_TRADING_SPEC.md and the byte-identical MASTER_TRADING_SPEC.txt. See SPEC_COMPLIANCE_MATRIX.md and KRYPTOMAN_AUDIT.md for verified implementation status and open release gates.

