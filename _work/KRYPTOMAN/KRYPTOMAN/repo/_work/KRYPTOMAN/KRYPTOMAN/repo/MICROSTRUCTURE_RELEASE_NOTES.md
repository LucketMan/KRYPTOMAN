# KRYPTONITE AI 3.2.32 — retained microstructure capabilities

This release retains the previously integrated microstructure module and its safety boundaries:
- Bybit public recent-trade aggressor flow, signed Volume Delta and sampled CVD.
- CVD and Volume Delta are one participation evidence family, never separate votes; the tape sample is attached only to 5m.
- Keltner channel expansion contributes within the existing volatility/location family.
- Confirmed liquidity sweeps and failed breakouts contribute within the existing market-structure family.
- Volume Profile POC/VAH/VAL/HVN/LVN is an OHLCV typical-price approximation, not trade-level VPVR.
- Structural stop/target geometry retains noise buffers, minimum distances and net R/R >= 1.50.
- Liquidation heatmap data remains optional unless a free, reliable public source is verified; unavailable data is not fabricated or made mandatory.


## NEWS performance diagnostics 4.1.3
NEWS 4.1.3 applies bounded Stack Exchange collection, Google News consent circuit-breaking/caching, and background refresh in MAIN. The patch targets the causes observed in the live 507.30s cycle without weakening the 50% full-text quality gate or reclassifying snippets; live improvement remains unverified until the next runtime cycle.
