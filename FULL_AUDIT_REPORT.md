# KRYPTONITE AI 3.2.36 — offline patch audit

Audit date: 14 December 2026. Source base: read-only Codespaces snapshot captured 13 December 2026 at 22:55:23 UTC, cross-checked against the 23:06 UTC runtime manifest. Workspace: `/workspaces/kryptonite-ai`.

## Source identity and scope

- The captured `main.py` and `news.py` SHA256 values match the runtime hashes in the 23:06 snapshot: MAIN 3.2.35 (`9f0fe6d345196e0ce6038c72765a6cc58b5ee9ccf66f333e36acf5f2a53341b3`) and NEWS 4.1.2 (`5851f3c31e633b3467e2cfc5f3ddadb9d6cd372034f53e0bc309b364303b322c`).
- Captured project: 15 runtime Python modules, 8 existing regression test modules, 15 documentation/configuration files. Two new NEWS regression tests were added in this offline patch set.
- The 23:06 workspace-state report showed a dirty checkout with staged, unstaged and untracked changes. Those user changes, runtime databases, archives, locks, secrets, Supabase and Mindpipe settings were not modified.
- The live snapshot reported MAIN PID 337060 running. This audit did not start, stop, or restart MAIN.

## Implemented in the offline patch set

### MAIN 3.2.36 — take-profit floors

- TP1 underlying-price move: `>= 0.30%`.
- TP2 underlying-price move: `>= 0.50%`.
- TP3 underlying-price move: `>= 1.00%`.
- These are minimum distances from planned entry, not leveraged ROI. Equality is accepted by the distance gate (with 8-decimal percentage normalization to avoid binary-float rejection), subject to all other validations.
- Structural S/R, swing and typed Fibonacci objectives only; positive net reward after fees/slippage/funding; TP2 Net R/R `>= 1.50`; conservative exchange tick rounding and post-rounding revalidation; late-entry/invalidation checks; otherwise NO TRADE.
- The 4/5 MTF evidence-family gate, intraday timeframe agreement, higher-timeframe support, two closed-candle confirmation, 10-symbol universe and existing timeframe settings are unchanged.

### NEWS 4.1.3 — latency and scan isolation

Live log evidence showed a NEWS cycle of 507.30 seconds, 40 publisher articles selected, 27.5% full-text rate, 97.5% analysis success, 95.56% RSS availability, repeated Stack Exchange errors and 52 redirects to `consent.google.com`.

- Stack Exchange collection uses three bounded recent-question requests (one per existing site) instead of fifteen sequential term searches; local incident, active-asset, recency and engagement filters remain.
- Google News resolver now caches outcomes and opens a 15-minute process-local circuit breaker after consent/redirect failures; fallback uses one HTTP attempt. Publisher-domain validation remains.
- MAIN refreshes NEWS on a daemon background thread and returns cached or PENDING context immediately, preventing publisher delays from blocking the market scan.
- Full-text and snippet/partial statuses remain distinct. The 50% full-text quality gate is unchanged. No paid API, credentials, OAuth/login or new source was added.

## Offline validation performed on this patch set

- `python -m py_compile *.py`: PASS.
- `PYTHONPATH="$PWD" pytest -q --import-mode=importlib`: 204 passed.
- `PYTHONPATH="$PWD" python -m unittest discover -v`: 198 passed.
- `news.run_self_tests()`: 41 PASS, 0 FAIL, 0 SKIP.
- New tests cover Stack Exchange request count, Google consent circuit breaker/cache, and non-blocking MAIN NEWS refresh.
- No live NEWS cycle was run during validation; no claim is made that the 27.5% full-text rate has already improved. The next live run must report fresh cycle duration, full-text rate, RSS availability and source diagnostics.

## Documentation and cleanup decision

All relevant Markdown/TXT documentation and the runtime SHA256 manifest were updated in the offline patch set. The earlier TP policy is retained as a clearly labelled historical record and superseded by the new 0.30/0.50/1.00% policy. No documentation or operational files were deleted: the snapshot contains no safely proven redundant project document, and deleting user material from a dirty checkout would be unsafe. `requirements*.txt`, release notes, audit reports, policy matrix and install inventory each have a distinct purpose.

## Installation status — NOT INSTALLED

This patch set has been prepared and validated in the assistant's working copy only. It has not been copied into the live Codespaces workspace. The active MAIN process was running in the snapshot; after installation, a controlled restart is required for the new code to take effect. Do not launch a second MAIN process.