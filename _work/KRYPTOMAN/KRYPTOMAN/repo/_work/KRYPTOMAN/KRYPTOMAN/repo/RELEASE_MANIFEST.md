# KRYPTONITE AI 3.2.36 — release manifest

## Runtime — 15 modules
adapter.py, blockchain.py, data_validator.py, decisions.py, emergency_risk.py, fibonacci.py, main.py, memory.py, microstructure.py, models.py, news.py, orderbook.py, risk.py, telegram.py, whales.py.

## Regression tests — 10 modules
test_component_selftests.py, test_emergency_risk.py, test_microstructure.py, test_mtf_policy_4of5.py, test_news_report_duration.py, test_news_latency_policy.py, test_news_background_refresh.py, test_signal_safety_regressions.py, test_spec_compliance.py, test_telegram_event_regression.py.

## Documentation and manifests
README.md, FULL_AUDIT_REPORT.md, RELEASE_AUDIT.md, RELEASE_MANIFEST.md, RELEASE_NOTES.txt, MICROSTRUCTURE_RELEASE_NOTES.md, MASTER_TRADING_LOGIC_COMPLIANCE.md, SPEC_COMPLIANCE_MATRIX.md, MTF_TP_POLICY_UPDATE_2026-12-13.md, NEWS_PERFORMANCE_DIAGNOSTICS.md, INSTALL_ALL_FILES.txt, SHA256SUMS_CURRENT_RUNTIME.txt.

## Validation and developer tooling
check.sh, requirements-dev.txt, requirements.txt, requirements-optional.txt, pytest.ini and .devcontainer/devcontainer.json.

## Preserved operational/user data
1.txt, kryptonite_runtime_state.json, news_archive.jsonl, data/*.sqlite3, JSONL histories, lock files, .env/Codespaces Secrets, Supabase and Mindpipe configuration. These are not cleanup targets.


## NEWS performance diagnostics 4.1.3
NEWS 4.1.3 bounds repeated Stack Exchange and Google News consent-redirect work; MAIN refreshes NEWS asynchronously so publisher delays do not block market scanning. Article-quality gates, source policy, publisher set and the 50% full-text threshold are unchanged. Live performance must be measured after installation.

## Historical MAIN 3.2.35 — structural target horizon correction
The former 8x-ATR maximum distance could make the mandatory TP floors unreachable in low-volatility markets (ATR%=0.03% limited targets to 0.24%, below the former TP1>0.50% floor). MAIN searches confirmed opposing S/R pivots, swing pivots and typed Fibonacci extensions within max(8x ATR, 2% of entry); the 2% minimum search window prevents low-ATR truncation while retaining a bounded structural horizon. Structural-only targets must still pass positive net reward after fees/slippage/funding, TP1>=0.30%, TP2>=0.50%, TP3>=1.00%, TP2 net R/R>=1.50, tick-rounded revalidation, and late-entry/invalidation checks. The 4/5 MTF and Net R/R quality gates were not relaxed; no synthetic ATR target was added. The TP minimums were changed only by the explicit user policy update. A low-volatility regression test covers the failure mode.

## Release versions

- MAIN: 3.2.36
- NEWS: 4.1.3
- TP floors: TP1 >= 0.30%, TP2 >= 0.50%, TP3 >= 1.00%
- NEWS: bounded Stack Exchange collection, Google News consent circuit breaker/cache, background refresh in MAIN.