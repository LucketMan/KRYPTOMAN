АКТУАЛЬНЫЙ НОРМАТИВНЫЙ СТАТУС — 17.12.2026
Контролирующий документ: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt.
Текущая скальпинговая MTF-политика: 5m задаёт направление; 15m обязательно подтверждает; 30m — обязательная структурная проверка (нейтральность допустима, подтверждённая противоположная структура блокирует); 1h — риск-контекст (противоположное направление требует 5/5 семейств на обоих первичных кадрах); 2h/4h — контекст без обязательной поддержки и автоматического veto; 1m — прогноз импульса и точка входа.
Другие документы описывают реализацию, тесты, эксплуатацию или историю и не могут вводить противоречащие торговые правила.
Last verified HEAD: 2a738d42c4ca9449f1a14de02f14b5563178f0ce. Codespaces sync/audit #50128058684: SUCCESS; exact HEAD, 66 tracked files, 0 missing/0 different, compileall PASS, pytest 298 passed/10 skipped/14 subtests, master MD/TXT audit and import main PASS. Focused regression #50128070237 PASS; Position Risk #50128070296 PASS (271 tests/10 skipped). PR #54 remains Draft/unmerged; main unchanged.
Открытые release gates: live Telegram, fresh read-only Supabase/restart recovery, out-of-sample signal-quality evaluation, Order Book equivalence review, 24/7 soak. Тесты не доказывают прибыльность.

KRYPTOMAN RUNNER STORAGE MAINTENANCE
Purpose: prevent obsolete runner workspaces and regenerable caches from accumulating without damaging project data.

Protected: active /workspaces/KRYPTOMAN source and .git, .env/secrets/credentials, Runner registration/configuration, Supabase/database data, temporary operator log, logs/, artifacts/, runtime state JSON, SQLite, news archive, virtual environments, Runner installation and _tool cache. Never run broad git clean or rm -rf against the project or Runner root. Delete only verified disposable caches and stale inactive workspace/log residue under the existing maintenance script policy.

Successful cleanup says nothing about trading correctness.