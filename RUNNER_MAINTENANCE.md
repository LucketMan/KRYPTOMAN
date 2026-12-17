АКТУАЛЬНЫЙ НОРМАТИВНЫЙ СТАТУС — 17.12.2026
Контролирующий документ: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt.
Текущая скальпинговая MTF-политика: 5m задаёт направление; 15m обязательно подтверждает; 30m — обязательная структурная проверка (нейтральность допустима, подтверждённая противоположная структура блокирует); 1h — риск-контекст (противоположное направление сохраняет 4/5 на каждом первичном кадре и требует усиленных проверок структуры, импульса/отката, пространства и Net R/R); 2h/4h — контекст без обязательной поддержки и автоматического veto; 1m — прогноз импульса и точка входа.
Другие документы описывают реализацию, тесты, эксплуатацию или историю и не могут вводить противоречащие торговые правила.
Текущий HEAD и статус CI/Codespaces подтверждаются только последним успешным workflow на точном SHA. Текущая ветка: feat/scalping-timeframe-policy (также PR #54 head ref feat/1m-impulse-forecast-entry). До прохождения regression и Codespaces exact-HEAD audit ветка не считается production-ready.
Открытые release gates: live Telegram, fresh read-only Supabase/restart recovery, out-of-sample signal-quality evaluation, Order Book equivalence review, 24/7 soak. Тесты не доказывают прибыльность.

KRYPTOMAN RUNNER STORAGE MAINTENANCE
Purpose: prevent obsolete runner workspaces and regenerable caches from accumulating without damaging project data.

Protected: active /workspaces/KRYPTOMAN source and .git, .env/secrets/credentials, Runner registration/configuration, Supabase/database data, temporary operator log, logs/, artifacts/, runtime state JSON, SQLite, news archive, virtual environments, Runner installation and _tool cache. Never run broad git clean or rm -rf against the project or Runner root. Delete only verified disposable caches and stale inactive workspace/log residue under the existing maintenance script policy.

Successful cleanup says nothing about trading correctness.