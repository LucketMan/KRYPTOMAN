# KRYPTONITE AI 3.2.36 — offline release audit

Audit date: 14 December 2026. Base: read-only Codespaces source snapshot 13 Dec 2026 22:55:23 UTC; live runtime hashes cross-checked at 23:06 UTC.

## Release versions in the prepared patch
- MAIN: 3.2.36.
- NEWS: 4.1.3.
- TELEGRAM: unchanged, 1.36.17.
- DECISIONS schema: unchanged, 4.1.5.
- ORDERBOOK: unchanged, 2.1.5.
- BLOCKCHAIN: unchanged, 26.12.11.

## Take-profit policy
TP1 `>= 0.30%`, TP2 `>= 0.50%`, TP3 `>= 1.00%` underlying-price distance from planned entry. Structural targets only; positive net reward after fees/slippage/funding; TP2 Net R/R `>= 1.50`; conservative tick rounding and post-rounding checks remain mandatory; exact boundary values are handled with 8-decimal normalization. No synthetic ATR/R-multiple targets.

## NEWS 4.1.3
The live log recorded a 507.30-second NEWS cycle and repeated Stack Exchange / Google News consent redirect failures. The patch bounds Stack Exchange to three requests, caches Google News resolver outcomes with a 15-minute consent/redirect circuit breaker, and moves MAIN's NEWS refresh off the market-scan thread. Source policy, publisher list, article quality filters and 50% full-text quality gate are unchanged. Actual improvement must be measured after the next live launch; it is not claimed as already verified.

## Offline verification
- Python compilation: PASS.
- `PYTHONPATH="$PWD" pytest -q --import-mode=importlib`: 204 PASS.
- `PYTHONPATH="$PWD" python -m unittest discover -v`: 198 PASS.
- NEWS offline self-tests: 41 PASS, 0 FAIL, 0 SKIP.
- No live Bybit, Telegram, publisher, RPC or long-duration soak certification was performed.

## Workspace safety and installation
The source snapshot showed a dirty Codespaces checkout and a running MAIN PID 337060. This preparation did not change the live workspace, stage/commit files, delete documents, alter secrets/databases/archives, or start/stop MAIN. The patch is NOT installed in Codespaces. A controlled file installation and restart are still required; do not start a second MAIN process.
