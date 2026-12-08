## Exness MT5 H1 adapter V1

A strict source normalizer was added at `market_pipeline/exness_mt5_h1_adapter_v1.py` for the existing Exness MT5 export shape (`<DATE>`, `<TIME>`, OHLC, `<TICKVOL>`, `<SPREAD>`).

It preserves `GBPUSDm` as the source symbol and `GBPUSD` as a separately declared canonical symbol. It keeps tick volume and spread in raw fields and does not promote either to verified real volume or transaction costs. It rejects any row outside 2016-2024, duplicate or out-of-order timestamps, invalid OHLC, negative tick volume, and missing source columns. A sidecar manifest records SHA-256, years present/missing, and limitations.

The timestamp conversion to UTC is an explicit adapter assumption because the export itself contains naive timestamps. It still requires source provenance and broker symbol-specification review.

This adapter is for source QA and read-only ingestion smoke testing only. It does not fill missing years/bars and is not authorized for the official 2016-2024 backtest, tuning, or profitability claims.

Command:

`python -m market_pipeline.exness_mt5_h1_adapter_v1 --source <mt5_export.csv> --output artifacts/normalized/GBPUSD_H1.csv --source-symbol GBPUSDm --canonical-symbol GBPUSD`
