# MTF M1 Source Intake Gate V1

**Mode:** PROJECT_AUDIT / governed source-intake tooling  
**Status:** structural intake only; not source authentication or production eligibility  
**Allowed development years:** 2016–2024 inclusive  
**Locked:** 2025 OOS and all mixed-year archives

## Purpose

Provide a repeatable, fail-closed structural audit for isolated annual GBPUSD M1 ZIPs. This is deliberately not a replacement for the historical source manifest, M1-to-six-timeframe reconciliation, Pivot V2, or Decision Brain.

## Accepted input names

- `HISTDATA_COM_MT_GBPUSD_M12016.zip` through `HISTDATA_COM_MT_GBPUSD_M12024.zip` (the 2024 suffix is `M12024.zip`; filenames are exact and year-specific)
- Exactly one CSV member named `DAT_MT_GBPUSD_M1_<year>.csv`
- At most one companion TXT metadata member

Mixed-year master archives are rejected by filename before opening. Any unexpected archive member is rejected.

## Checks

- Archive SHA-256
- Exact archive/member year agreement
- Seven-field HistData observed row layout: date,time,open,high,low,close,volume
- Parseable date/time preserved as written; no timezone localization or UTC conversion
- Numeric/finite values, non-negative volume, OHLC consistency
- Duplicate timestamps and non-monotonic rows

Gaps are reported as an open issue, not automatically classified as corruption: FX sessions naturally contain non-trading intervals and this tool has no authoritative session calendar.

## Explicit non-claims

A structural pass does not authenticate provider identity, broker/feed lineage, UTC/timezone/DST, source publication/availability time, revision policy, native immutable bar IDs, or the relationship to any previously assembled master. It does not produce `source_bar_id`, `available_at`, pivot IDs, Pivot V2 events, legacy `mtf_trend_score`, or Decision Brain evidence.

The observed HistData seven-field format has no per-row native ID. Composite identity remains blocked until source clock and namespace/revision semantics are separately evidenced and approved.

## Run

```bash
python tools/mtf_source_intake_gate_v1.py /path/HISTDATA_COM_MT_GBPUSD_M12016.zip ... /path/HISTDATA_COM_MT_GBPUSD_M12024.zip --output mtf_source_intake_report.json
python -m unittest discover -s tests -p 'test_mtf_source_intake_gate_v1.py'
```

The report must show all nine years and `STRUCTURAL_PASS_SOURCE_AUTHENTICATION_STILL_REQUIRED` before the next gate can be considered. Even then, historical source authentication and clock evidence remain separate blockers.
