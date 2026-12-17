АКТУАЛЬНЫЙ НОРМАТИВНЫЙ СТАТУС — 17.12.2026
Контролирующий документ: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt.
Единственная торговая логика: 19-раздельная спецификация владельца KRYPTOMAN. Другие документы не вводят альтернативных правил и не ослабляют MTF, 4/5 families, структуру, риск, fees, TP/Net RR или lifecycle 1M.
Проверка родительского HEAD 295493019088d1a991fc62f7335a294305e3fcdd: Codespaces sync run #255 SUCCESS; 66 tracked files matched (0 missing/0 different); Python compile PASS; pytest 308 passed, 10 skipped, 14 subtests; import main PASS; master spec section/anchor audit PASS. Этот результат предшествует текущему документационному commit. Повторный sync/full audit нового HEAD обязателен.
Открытые release gates: live Telegram, fresh read-only Supabase/restart recovery, out-of-sample signal-quality evaluation, Order Book equivalence review, 24/7 soak. PR #54 Draft/unmerged; main unchanged. Старые статусные блоки ниже — только история, не текущие утверждения.

MICROSTRUCTURE / IMPULSE FORECAST RELEASE NOTES
The 1m impulse forecast is integrated into the existing MAIN and scenario/risk pipeline. It uses corroborating market evidence, structural target and invalidation, one-shot prepared/approaching/cancelled events, zone-touch arming, exclusion of the touch candle, and later closed-1m-candle pullback confirmation. Existing MTF, 4/5 family, Participation, structural SL/TP, fee and Net R/R gates remain mandatory. No separate scanner, private exchange trading API or automatic execution is added.

The lifecycle and safety boundaries are governed by MASTER_TRADING_SPEC.md/.txt. Current tests and remaining release gates are in KRYPTOMAN_AUDIT.md.

