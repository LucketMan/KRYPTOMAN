

> **LATEST REPOSITORY STATUS — 17 DECEMBER 2026 (PR #55, NOT YET MERGED OR VERIFIED IN CODESPACES)**
> Current review branch: `fix/scalping-rules-final-alignment`; HEAD `6337479401a9dbb5b1cc79c77a2bbde7743415eb`. It includes current `main` at `f516c9c62ead8dae5ba22257a661780a06594075` (0 commits behind). PR #55 is open/draft. This revision aligns the 1h countertrend policy with the master requirement: keep 4/5 families on each closed 5m and 15m frame, require strengthened structure/impulse-pullback/room/Net R/R checks, and do not add a 5/5 gate. No CI run is recorded for this exact SHA; Codespaces exact-HEAD sync, full regression, MD/TXT audit and import check remain unverified. Historical snapshots below are archival, not proof for this revision. Release gates remain open: historical/out-of-sample signal quality, controlled Telegram delivery, current read-only Supabase/restart check, Order Book equivalence review and sustained 24/7 soak. Do not claim production readiness or profitability.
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