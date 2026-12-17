АКТУАЛЬНЫЙ НОРМАТИВНЫЙ СТАТУС — 17.12.2026
Контролирующий документ: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt.
Текущая скальпинговая MTF-политика: 5m задаёт направление; 15m обязательно подтверждает; 30m — обязательная структурная проверка (нейтральность допустима, подтверждённая противоположная структура блокирует); 1h — риск-контекст (противоположное направление требует 5/5 семейств на обоих первичных кадрах); 2h/4h — контекст без обязательной поддержки и автоматического veto; 1m — прогноз импульса и точка входа.
Другие документы описывают реализацию, тесты, эксплуатацию или историю и не могут вводить противоречащие торговые правила.
Последний проверенный parent HEAD 25268599: focused regression 298 passed, 10 skipped, 14 subtests; Position Risk and Reversal PASS; Codespaces sync/audit run 50125956621 PASS, 66 tracked files, 0 missing/0 different. Текущий статусный commit меняет только документы и должен пройти новый exact-HEAD audit. Ветка: feat/scalping-timeframe-policy (PR #54 head ref feat/1m-impulse-forecast-entry). Production-ready не заявляется.
Открытые release gates: live Telegram, fresh read-only Supabase/restart recovery, out-of-sample signal-quality evaluation, Order Book equivalence review, 24/7 soak. Тесты не доказывают прибыльность.

KRYPTOMAN RUNNER STORAGE MAINTENANCE
Purpose: prevent obsolete runner workspaces and regenerable caches from accumulating without damaging project data.

Protected: active /workspaces/KRYPTOMAN source and .git, .env/secrets/credentials, Runner registration/configuration, Supabase/database data, temporary operator log, logs/, artifacts/, runtime state JSON, SQLite, news archive, virtual environments, Runner installation and _tool cache. Never run broad git clean or rm -rf against the project or Runner root. Delete only verified disposable caches and stale inactive workspace/log residue under the existing maintenance script policy.

Successful cleanup says nothing about trading correctness.