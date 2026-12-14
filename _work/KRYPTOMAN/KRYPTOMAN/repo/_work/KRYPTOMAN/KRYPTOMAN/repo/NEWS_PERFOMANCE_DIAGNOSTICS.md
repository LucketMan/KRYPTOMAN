# NEWS performance diagnostics — 4.1.3

## Evidence from live Codespaces log (13 Dec 2026)

A completed NEWS cycle took 507.30 seconds (8m 27s). It selected 40 publisher articles; the full-text quality rate was 27.5%, below the unchanged 50% quality gate. Analysis success was 97.5% and RSS availability was 95.56%, so the dominant problem was not general RSS availability or rule-based analysis failure.

The log showed 15 sequential Stack Exchange API queries, repeated 400/429/timeouts; seven community RSS requests shared the Reddit host and encountered cooldown/rate-limit effects; and Google News produced 52 redirects to `consent.google.com`. Repeating a consent redirect cannot improve publisher extraction and consumed time.

## 4.1.3 bounded latency changes

- Stack Exchange remains a free, public, unauthenticated source. Collection now makes one bounded recent-question request per existing site (three requests instead of fifteen sequential query requests), then applies the same local incident, active-asset, recency and engagement filters. It remains technical context only and requires independent confirmation.
- Google News publisher resolution still validates publisher domains and tries local token decoding first. A consent/redirect failure now opens a 15-minute process-local circuit breaker; failed and successful wrapper resolutions are cached. The fallback uses one HTTP attempt. It does not treat Google consent pages as article text.
- Full-text and snippet/partial statuses remain distinct. The 50% full-text quality gate is unchanged; snippets are never relabelled as full text. No paid API, key, OAuth or login was added, and the source list/policy is unchanged.
- MAIN now starts NEWS refresh in a daemon background worker and immediately uses the last cached snapshot (or `PENDING` on first launch). A slow publisher cannot block the market scanner for several minutes. NEWS remains supporting context only; it cannot create a trade direction.

## Retained quality and trading gates

No article-quality threshold, MTF gate, technical voting rule, orderbook policy, entry/SL/TP structure, fee/slippage/funding calculation, or user-confirmed position-monitoring rule was weakened. NEWS errors produce unavailable/stale context, never a directional substitute.
