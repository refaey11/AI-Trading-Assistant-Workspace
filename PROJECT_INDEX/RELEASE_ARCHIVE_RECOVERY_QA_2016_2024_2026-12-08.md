# Release Archive Recovery QA — 2016–2024

Date: 2026-12-08  
Repository: `refaey11/AI-Trading-Assistant-Workspace`  
Recovery PR: #158 (draft; do not merge without explicit approval)  
Source: GitHub Release `workspace-v1`

## Scope and OOS boundary

Recovered only CSV archive members whose full member path explicitly contains exactly one year token in 2016–2024. Members with no explicit year, multiple years, 2025+, or unsafe paths were skipped without opening their contents. The ZIP central directory was used for member-name/size inventory; this is metadata inspection, not reading CSV rows.

2025 remains locked OOS. No 2025 or later CSV member was extracted, parsed, tuned on, or used for a test.

## Recovery result

The five symbol-specific Market Structure and MTF Alignment archives yielded 36 CSVs per symbol:

- 27 Market Structure files: M5, M15, M30 for each year 2016–2024.
- 9 MTF Alignment files: one M5-base alignment file per year 2016–2024.

| Symbol | CSV files | Total rows | M5 Structure rows | M15 Structure rows | M30 Structure rows | MTF rows |
|---|---:|---:|---:|---:|---:|---:|
| EURUSD | 36 | 1,679,296 | 671,659 | 223,984 | 111,994 | 671,659 |
| GBPUSD | 36 | 1,679,175 | 671,601 | 223,978 | 111,995 | 671,601 |
| USDCAD | 36 | 1,655,025 | 661,948 | 220,747 | 110,382 | 661,948 |
| USDJPY | 36 | 1,679,497 | 671,738 | 224,013 | 112,008 | 671,738 |
| XAUUSD | 36 | 1,571,881 | 628,608 | 209,699 | 104,966 | 628,608 |
| **Total** | **180** | **8,264,874** | **3,305,554** | **1,102,421** | **551,345** | **3,305,554** |

Totals: 135 Market Structure files (4,959,320 rows) and 45 MTF Alignment files (3,305,554 rows).

## Structural QA

- All 180 recovered CSVs parsed successfully.
- All timestamps parsed successfully, were monotonic within each file, and had no duplicates.
- For every symbol and each of the nine years, the M5 Structure timestamp sequence exactly matched the corresponding MTF Alignment timestamp sequence (45/45 yearly comparisons passed).
- Market Structure schema: 27 columns.
- MTF Alignment schema: 106 columns, including `mtf_trend_score`, `mtf_bullish_count`, `mtf_bearish_count`, `mtf_neutral_count`, and trend-regime/structure/candlestick evidence fields for M5, M15, M30, H1, H4, and D1.
- The recovered Structure and MTF feature CSVs do not contain raw OHLC candle fields or a volume field. They are feature/evidence tables, not a replacement for raw market bars or Volume Confirmation inputs.
- The MTF Alignment files have no nulls in `mtf_trend_score` or `M5_trend_regime`. Higher-timeframe warm-up null counts across all five symbols are: M15=130, M30=272, H1=542, H4=1,763, D1=9,096. These remain null; no imputation or row dropping was performed.

## Source digests

The recovery workflow verified the ten source ZIPs against their GitHub Release SHA256 digests before ZIP member inspection:

- EURUSD Market Structure: `5d655c82f6acc40f586784890a4159b3ca9ccbbc828298c4f41b6fdd83253a67`
- GBPUSD Market Structure: `91117804bcffb66da9e8cae61b92b0a86c18b19c7007178b9d04f9bc8aaee275`
- USDCAD Market Structure: `28f7f4c2c304b8a90cd128e4fd70bda20053bd6ba60c04b702ae1803a3625f16`
- USDJPY Market Structure: `52e9108b987e5337dbbef0847f0d43b6ddd71e20fb833da9018f69647e61003a`
- XAUUSD Market Structure: `b5d55ca975fc7f8786e88be58123b1d0ac02a81823de50bb05acace0a9932d30`
- EURUSD MTF Alignment: `a251c37a9b1dd46ac5cf7220c66ba3ec46fe891e522db08d012e6a5070a5f011`
- GBPUSD MTF Alignment: `f2149e7d3051ea0c5b205a82ae9e187b2eac292bafbac1cd2db512f0e902ed53`
- USDCAD MTF Alignment: `e25348509f53252034bbe7e46497a5feda394b02aa0f900bc23dea1566b9a341`
- USDJPY MTF Alignment: `dbd0e380ad428e64a190019e8aceea0c69877ac730a42d10f09f4dacf02639ca`
- XAUUSD MTF Alignment: `c1318ee23b46b8de7304b9c9d3eb73648a5bcbb1705580d787505c81614d624c`

## Date-bounded raw M1 master recovery — USDCAD

The USDCAD M1 master archive passed the metadata gate: its `YEAR_VALIDATION.json` lists exactly 2016–2024, and `MASTER_SUMMARY.json` spans 2016-01-03 17:00:00 through 2024-12-31 16:58:00. Only after that gate passed was `USDCAD_M1_MASTER_2016_2024.csv` extracted.

Raw-file QA (3,281,224 rows; 8 columns):

- All timestamps parse; years are exactly 2016–2024; monotonic order; zero duplicate timestamps.
- No nulls in timestamp/OHLC/volume/availability/source; no invalid OHLC rows.
- Every volume value is zero and `volume_available=False` (3,281,224 rows). This is not a usable volume source.
- Grouping M1 timestamps into 5-minute buckets yields 661,948 M5 buckets. Their timestamp sequences match the USDCAD M5 Market Structure files exactly in all nine years (9/9).
- 19,562 M5 buckets contain fewer than five M1 rows; these incomplete groups are preserved and must not be silently repaired or treated as complete bars.
- The source column identifies `HistData`. This establishes timestamp/bar-index parity with the existing M5 feature output, not proof that HistData is the authoritative source used by the original feature producer. Raw OHLC parity against the separate `MULTI_TF_MARKET_DATA_V1.zip` remains untested because that archive's raw CSVs are mixed/unknown-span and remain unopened.

The archive's year-validation metadata reports duplicate rows in some annual source inputs, while the extracted master file itself has zero duplicate timestamps; this difference is retained as a provenance/assembly note and is not silently reconciled.

## Date-bounded raw M1 master recovery — XAUUSD

The XAUUSD M1 master archive passed the metadata gate: its `YEAR_VALIDATION.json` lists exactly 2016–2022, and `MASTER_SUMMARY.json` spans 2016-01-03 18:01:00 through 2022-12-30 16:57:00. Only after that gate passed was `XAUUSD_M1_MASTER_2016_2022.csv` extracted.

Raw-file QA (2,474,426 rows; 8 columns):

- All timestamps parse; years are exactly 2016–2022; monotonic order; zero duplicate timestamps.
- No nulls in timestamp/OHLC/volume/availability/source; no invalid OHLC rows.
- Every volume value is zero and `volume_available=False` (2,474,426 rows). This is not a usable volume source.
- Grouping M1 timestamps into 5-minute buckets yields 495,681 M5 buckets. Their timestamp sequences match the XAUUSD M5 Market Structure files exactly for 2016–2022 (7/7).
- 2,792 M5 buckets contain fewer than five M1 rows; incomplete groups are preserved.
- The source column identifies `HistData_2016_2022`. This establishes timestamp/bar-index parity only, not proof that HistData was the original feature producer's authoritative source. No XAUUSD M1 master is available here for 2023–2024.

## Annual HistData candidates — 2020–2024 compatibility result

The release also contains year-bounded HistData M1 archives for most 2020–2024 symbol/year combinations (GBPUSD 2020 is absent). They were recovered separately as alternative-source candidates, not treated as TitanFX or original producer data. All 2020–2024 candidate files have zero volume. Duplicate timestamp groups are present in most files (usually 60 keys/year; USDCAD 2023 has 59); duplicate OHLC records are identical.

M1-to-M5 timestamp comparison against the recovered Structure outputs:

| Symbol | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| EURUSD | mismatch | mismatch | mismatch | mismatch | mismatch |
| GBPUSD | no archive | mismatch | mismatch | mismatch | mismatch |
| USDCAD | exact | exact | exact | exact | exact |
| USDJPY | mismatch | mismatch | mismatch | mismatch | mismatch |
| XAUUSD | exact | exact | exact | exact | exact |

For USDCAD, the 2020–2024 HistData candidate M1 timestamps and OHLC values match the date-bounded USDCAD M1 master exactly after removing identical duplicate timestamps (5/5 years). For XAUUSD, the same exact M1 master parity holds for 2020–2022 (3/3 years); XAUUSD 2023–2024 candidates match Structure M5 timestamps but have no corresponding date-bounded M1 master in this Release.

For EURUSD, GBPUSD and USDJPY, the 2020–2024 HistData candidates do not match the recovered Structure M5 timestamp sets. This is consistent with their mixed-master README metadata describing TitanFX as the 2020–2026 source. These HistData candidates must not be substituted for the TitanFX-based data/features. GBPUSD 2020 remains a raw-data gap.

This confirms that the HistData source is a valid historical lineage candidate for USDCAD/XAUUSD but is not compatible with the current Structure time index for EURUSD/GBPUSD/USDJPY in 2020–2024. No volume confirmation is possible from these candidates.

## Mixed 2016–2026 M1 master archives — metadata only

The EURUSD, GBPUSD and USDJPY M1 master ZIPs each contain one large raw CSV named for the full 2016–2026 span plus README/validation metadata. The fail-closed selector found no separately named annual raw CSV members, so all three mixed-span master CSVs remain unopened. Their README files describe legacy 2016–2019 historical data (volume unavailable/zero) merged with TitanFX M1 for 2020–2026 (non-zero tick volume), with exact overlaps deduplicated in favor of TitanFX. Timezone normalization is not documented/complete.

Metadata-only summaries report the master files end on 2026-06-30. Their volume-availability totals and row counts cover the mixed 2016–2026 window and must not be used as 2016–2024 metrics. No raw 2025/2026 rows were read. EURUSD metadata also identifies its legacy rows as `zenodo` and TitanFX rows as `titan`; GBPUSD/ USDJPY summaries show the same broad volume-available/unavailable split. These summaries do not provide a clean, independently verifiable year-level partition for the mixed raw CSVs.

The 2016–2019 annual HistData candidate archives recovered separately provide historical OHLC/time-index QA for all five symbols. For EURUSD/GBPUSD/USDJPY, they are not asserted to be exact raw OHLC copies of the unopened mixed master CSVs; only M5 timestamp parity against the recovered Structure feature outputs is established.

## Annual HistData M1 candidate recovery — 2016–2019

Twenty year-bounded annual Release archives were SHA256-verified and extracted: one candidate file per symbol/year for EURUSD, GBPUSD, USDCAD, USDJPY and XAUUSD (2016–2019). These are quarantined historical-source candidates, not a replacement for TitanFX 2020–2024 data.

| Symbol | M1 rows (2016–2019) | M5 timestamp parity |
|---|---:|---:|
| EURUSD | 1,489,451 | 4/4 years exact |
| GBPUSD | 1,488,341 | 4/4 years exact |
| USDCAD | 1,476,184 | 4/4 years exact |
| USDJPY | 1,488,100 | 4/4 years exact |
| XAUUSD | 1,412,241 | 4/4 years exact |

Across all 20 annual files:

- All timestamps parse and all OHLC rows pass the high/low consistency checks.
- All volume values are zero.
- Each symbol's 2019 file has 60 duplicate timestamp keys (120 duplicate rows); the duplicated OHLC records are identical. The 2016–2018 files have no duplicate timestamps.
- After grouping M1 timestamps into 5-minute buckets, all 20 yearly timestamp sequences match the corresponding M5 Market Structure timestamps exactly. This is time-index parity, not OHLC feature parity.
- The M1 master files for USDCAD (2016–2024) and XAUUSD (2016–2022) were also compared against the annual candidate source for 2016–2019: after removing the 60 identical duplicate timestamp rows in each 2019 annual file, timestamps and all OHLC values match exactly for all eight symbol/year comparisons (USDCAD 4/4, XAUUSD 4/4). This confirms the HistData candidate files are the historical input lineage represented in those two master files.
- For EURUSD, GBPUSD and USDJPY, the mixed 2016–2026 master CSVs remain unopened, so direct raw M1-to-master OHLC parity is not claimed. Their README metadata describes legacy historical 2016–2019 data merged with TitanFX 2020–2026, but exact provider identity for these annual candidate ZIPs is not independently proven by raw master comparison.

The annual candidates are useful for historical OHLC/time-index QA only. Their zero volume makes them unusable for Volume Confirmation. Duplicate timestamps must remain explicitly handled; no rows are silently deduplicated in the preserved candidate artifacts.

## Separate MULTI_TF_MARKET_DATA archive — metadata-only result

The Release asset `MULTI_TF_MARKET_DATA_V1.zip` was SHA256-verified (`77dfc47d235d569876b97ff8980bab715a09d1ca5fc50909c37001a11a48f729`). Its ZIP inventory contains 30 market-data CSV members with names such as `<SYMBOL>_<TIMEFRAME>.csv`, with no explicit year in their paths. All 30 raw CSV members were skipped and never opened.

Only two small metadata files were extracted: `README.json` and `MANIFEST.csv`. The README says version V1, assets=[USDCAD], timeframes=[M30,H1,H4,D1], OHLC aggregation first/max/min/last, volume=sum, no synthetic M1 bars, and source timestamps retained without timezone conversion. The manifest, however, lists five symbols (EURUSD, GBPUSD, USDCAD, USDJPY, XAUUSD) and six timeframes (M5/M15/M30/H1/H4/D1). This README/manifest scope mismatch is unresolved. Neither file provides a year-by-year coverage boundary.

The manifest's total row counts also exceed the known 2016–2024 GBPUSD MTF row counts in the earlier reconciliation (e.g. GBPUSD M5 782,976 vs 671,601), so the archive cannot be assumed to be development-only. It remains quarantined: no market CSV was opened, and no volume or OHLC values from it were used. Its volume-availability counts are metadata only and are not proof of a clean 2016–2024 volume source.

## Remaining blockers

1. Original producer implementation/formulas for `trend_regime`, `mtf_trend_score`, and the full Market Structure feature set have not been recovered. Existing feature outputs are preserved as evidence; formulas must not be inferred or silently rebuilt.
2. `VOLUME_CONFIRMATION_V2` producer/source contract and authoritative volume inputs remain missing.
3. The recovered Structure/MTF CSVs do not contain raw OHLC bars, so they cannot independently authorize an official backtest.
4. Timestamp timezone/session semantics and source-specific freshness rules still require authoritative producer documentation.
5. The separate `MULTI_TF_MARKET_DATA_V1.zip` Release archive is being added to the same fail-closed recovery workflow. Its CSV members will only be opened if each member path explicitly identifies exactly one allowed year 2016–2024; mixed-span or ambiguous members will remain unopened.

## Authorization status

These recovered files are quarantined QA/evidence inputs only. This report does not authorize official backtesting, tuning, live signals, dynamic MTF runtime authorization, Volume confirmation, or live execution. Risk remains a hard gate; missing/stale/invalid/conflicting evidence must continue to abstain/NO_TRADE.
