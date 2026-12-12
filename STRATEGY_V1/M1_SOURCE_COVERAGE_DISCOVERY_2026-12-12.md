# Adaptive Multi-Evidence Strategy V1 — M1 Source Coverage Discovery

Date: 2026-12-12
Branch: strategy/adaptive-multi-evidence-v1-audit
Mode: Dropbox metadata-only inventory + public vendor documentation review
No ZIP payloads were opened in this discovery.

## 1. Corrected pair coverage

The previous addendum's M1 source search was too narrow. A broader Dropbox filename search found complete year-specific HistData MetaTrader M1 ZIP sets for four major pairs:

| Pair | Years found | Coverage |
|---|---|---|
| GBPUSD | 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024 | 9/9 |
| EURUSD | 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024 | 9/9 |
| USDJPY | 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024 | 9/9 |
| USDCAD | 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024 | 9/9 |
| USDCHF | No matching year-specific M1 files found in Dropbox search | 0/9 located |
| AUDUSD | No matching year-specific M1 files found in Dropbox search | 0/9 located |
| NZDUSD | No matching year-specific M1 files found in Dropbox search | 0/9 located |

This establishes metadata-level file availability only. It does not establish content integrity, row coverage, source identity, or usability. Each year-specific archive must pass the source intake gate and SHA-256 inventory before research admission.

The separate mixed-year `*_M1_MASTER_2016_2026_V1.zip` archives are not used. The separate H1 2016-2025 master ZIPs are not opened. No 2025 or 2026 payload was accessed.

## 2. Source file naming

The located year-specific archives use the exact pattern:
- `HISTDATA_COM_MT_GBPUSD_M1<year>.zip`
- `HISTDATA_COM_MT_EURUSD_M1<year>.zip`
- `HISTDATA_COM_MT_USDJPY_M1<year>.zip`
- `HISTDATA_COM_MT_USDCAD_M1<year>.zip`

where year is 2016 through 2024 inclusive. File sizes and Dropbox IDs are available from the connected Dropbox search results; exact revision IDs and SHA-256 digests must be pinned during actual download.

## 3. Vendor source caveats (official HistData FAQ)

Official HistData documentation states:
- It supplies M1 and tick data, organized by pair/year/month.
- Bar-based OHLC prices are based on tick Bid.
- Bar-based delivered data has no usable trading-volume information; HistData says it removes volume from bar data because spot-FX volume is broker-specific.
- The documented timestamp zone is EST without daylight-saving adjustments.
- The free data is provided without warranty or certification.
- Generic ASCII tick data includes Bid, Ask and a volume/count field.

Sources:
- https://www.histdata.com/f-a-q/
- https://www.histdata.com/download-free-forex-data/

Implications:
1. The M1 files can support price-only OHLC research if their actual content and provenance pass admission.
2. Do not treat the M1 volume column as real volume or use it as confirmation. If the field is zero, constant, absent or otherwise non-informative, keep volume status UNAVAILABLE.
3. A separate tick-data-derived activity proxy may be researched only with explicit source and method labels; it is not consolidated FX volume.
4. Preserve raw timestamps. The vendor-declared fixed EST/no-DST policy is metadata, not permission to silently coerce every naive timestamp to UTC. Any conversion must be an explicit, versioned source-clock adapter with tests and clear provenance.
5. Because the vendor disclaims certification, validate files structurally and compare sample price data against an independent broker/vendor before treating results as robust.

## 4. Seven-pair acquisition path

HistData's public FAQ lists all seven major pairs in scope: EUR/USD, GBP/USD, USD/JPY, USD/CHF, AUD/USD, NZD/USD and USD/CAD. Therefore, a same-vendor acquisition route exists for the three pairs not located in Dropbox.

The missing three must be acquired as separate 2016-2024-only annual files (or equivalent month slices), with no 2025 payload included. Keep the source identical across all seven pairs where possible. Do not mix the four stored HistData sets with a different provider for the remaining pairs without a documented cross-vendor comparability audit.

## 5. Updated disposition

- Four of seven pairs have a complete 2016-2024 year-specific M1 archive set located in Dropbox at metadata level.
- Three of seven pairs require acquisition from the same HistData source.
- None of the 36 located annual ZIPs has yet passed a fresh byte-level SHA/content audit in this strategy branch.
- No M1 payloads were opened during this inventory.
- No volume signal is approved from these HistData M1 files.
- 2025 remains fully locked.
