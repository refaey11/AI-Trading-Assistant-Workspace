# MT5 Raw Capture V1.3 — Source Clock Compatibility Audit

**Date:** 2026-12-03  
**Base branch:** `current-stack-dev-backtest-2016-2024-v3`  
**Base SHA:** `34f2f8ca89d0cb1b437d0bdf8bd9fbfd7e5a2f6e`  
**Scope:** Documentation-only audit of V1.3 reuse. No runtime or Decision Brain changes.  
**Status:** REUSE CANDIDATE — CLOCK/SCHEMA ACCEPTANCE BLOCKED.

## 1. Decision

Reuse the existing V1.3 work as the candidate raw-capture path; do not create a second collector. Do not transplant or execute its timestamp contract as UTC yet. Keep the existing V1/V1.2 code and schemas unchanged. Keep V1.3 isolated from Decision Runtime and the canonical MTF join until the clock and availability contract is explicitly approved.

PR #131 is based on PR #130's clock-provenance work and is not a clean independent patch against the development branch. Its successful GitHub Actions run validates the V1.3 Python contract tests only; it does not prove MQL5 EA compilation, terminal behavior, clock synchronization, or six-timeframe close-boundary behavior.

## 2. Official MetaQuotes references reviewed

1. MqlRates structure: https://www.mql5.com/en/docs/constants/structures/mqlrates  
   The `time` member is documented as the **period start time**. This is a bar-open label, not a bar-close or first-availability timestamp.

2. Python `copy_rates_from`: https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesfrom_py  
   MetaQuotes states that MT5 stores tick and bar open time in UTC and that data received from the terminal has UTC time. This is authoritative documentation for the Python integration interface. It does not, by itself, prove that the reviewed native MQL5 EA's custom ISO formatter preserves the same intended time-domain semantics in every broker/terminal build. Validate the native EA output against the Python API on identical symbol/timeframe/bar records before promoting the EA field to trusted UTC.

3. Python `copy_rates_range`: https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesrange_py  
   Repeats the UTC statement for bars returned by the Python integration.

4. `TimeCurrent`: https://www.mql5.com/en/docs/dateandtime/TimeCurrent  
   Returns the last known server time, i.e. time of the last quote receipt. It is not a retrieval clock and can remain unchanged when quotes stop arriving.

5. `TimeTradeServer`: https://www.mql5.com/en/docs/dateandtime/timetradeserver  
   Returns a calculated current trade-server time; calculation occurs in the client terminal and depends on computer time settings. Treat as a diagnostic estimate, not an independently trusted UTC clock.

6. `TimeGMT`: https://www.mql5.com/en/docs/dateandtime/timegmt  
   Returns GMT calculated taking into account the local computer's DST setting. The result depends on local computer clock/time-zone correctness; do not treat it as synchronized UTC without independent host clock evidence.

7. MetaQuotes explanation of universal time: https://www.mql5.com/en/book/common/timing/timing_gmt  
   Explicitly describes `TimeGMT() = TimeLocal() + TimeGMTOffset()` and notes accuracy depends on the local computer clock being correctly set.

## 3. Required field semantics

| Field | Safe current meaning | Acceptance |
|---|---|---|
| `bar_time_mt5_utc` / raw `MqlRates.time` | MqlRates period-start label; native EA serialization must be cross-checked against Python API on identical bars | UNVERIFIED for native EA until comparison evidence is attached |
| `bar_time_server` | Preserve raw source value separately if source provides it; do not infer historical broker offset | UNAVAILABLE unless captured distinctly |
| `bar_close_time_utc` | Exact close instant not supplied by MqlRates.time | MUST NOT be synthesized by adding timeframe duration |
| `retrieved_at_utc` | Capture observation time from a separately documented, synchronized clock | UNAVAILABLE until host clock source/synchronization/uncertainty are recorded |
| `TimeCurrent` | Last known quote/server time | Diagnostic only; not retrieval time |
| `TimeTradeServer` | Terminal-calculated server-time estimate | Diagnostic only |
| `TimeGMT` | GMT calculated from local machine clock and DST settings | Diagnostic only until host clock trust is established |
| `is_closed` | EA requests CopyRates shift 1 and marks the selected prior bar closed | Intended path; verify on all six timeframes and session boundaries |

## 4. Compatibility boundary

- Preserve official timeframe family: M5, M15, M30, H1, H4, D1.
- Preserve raw OHLC, tick volume, real volume, spread, symbol, broker/server identity, source identity, and capture version.
- Keep tick volume and real volume distinct.
- Do not emit or infer the seven derived Brain MTF fields.
- Do not modify `mtf_brain_input_join_v1.py` or `dynamic_mtf_binding_adapter_v1.py`.
- Do not pass raw or unverified timestamps into the canonical UTC as-of join.
- V1.3 currently needs a Forex-only symbol filter or a separately approved explicit symbol allowlist before it can be used as the intended FX capture source. Do not silently capture every Market Watch instrument.
- Do not alter V1/V1.2 schemas or backfill historical provenance.
- 2016–2024 historical timestamp provenance remains separately blocked; 2025 remains locked and untouched.

## 5. Minimum evidence before V1.3 runtime acceptance

1. Pin the exact terminal build, broker server identity, account mode (Demo), symbol, and capture EA version.
2. On the same terminal and symbol, compare native EA `MqlRates.time` output with Python `copy_rates_from_pos`/equivalent UTC-aware output for the exact same closed bars across M5/M15/M30/H1/H4/D1.
3. Preserve raw outputs and comparison results; no manual timezone offsets or timestamp rewriting.
4. Verify shift-1 closed-bar selection and boundary behavior across a new bar close, quiet feed, weekend/session gap, and terminal restart.
5. Record host clock synchronization source and measured uncertainty before any host-derived observation time is called trusted UTC.
6. Keep `bar_close_time_utc` absent unless a separately documented and tested source provides its semantics.
7. Add deterministic fixtures for missing/stale/out-of-order/duplicate/conflicting rows and preserve old V1/V1.2 compatibility.
8. Confirm the EA has no trade/order APIs and that runtime remains read-only.

## 6. Current gate status

- V1.3 source code review: REVIEWED.
- PR #131 Python workflow: PASS (scope limited to its tests).
- Official MqlRates period-start semantics: DOCUMENTED.
- Python integration bar UTC semantics: DOCUMENTED.
- Native EA timestamp equivalence to Python API: PENDING.
- Host clock synchronization/uncertainty: PENDING.
- Six-timeframe MT5 Demo boundary evidence: PENDING.
- Forex-only symbol filtering compatibility: PENDING.
- V1.3 runtime acceptance: BLOCKED.
- Decision Runtime / canonical MTF join: NOT CONNECTED.
- Derived MTF feature production: NOT AUTHORIZED.
- Historical parity: BLOCKED.
- 2025 OOS: LOCKED / NOT TOUCHED.
- Live or demo order execution: NOT AUTHORIZED.

## 7. Change control

This audit is documentation-only. It does not copy PR #131 code, cherry-pick PR #130/PR #136, modify existing capture modules, modify Decision Brain, run MT5, or enable trading. The branch is based directly on the approved development base SHA above. The PR is for review only and must not be merged until the explicit evidence gates are satisfied.


## 8. Native EA code-path review (PR #131 source)

Reviewed `MT5_Raw_Capture_Only_V1_3.mq5`, `mt5_csv_ingest_v1_3.py`, and `mt5_raw_capture_contract_v1_3.py` from the PR #131 branch.

### Confirmed safe properties
- The EA calls `CopyRates(symbol, tf, 1, 1, rates)`, selecting one prior bar by shift 1.
- It writes the raw numeric `rates[0].time` value and labels its source `MT5_MQLRATES_DATETIME_RAW`; it does not append a `Z` or claim UTC.
- The CSV contract requires `bar_time_utc_status=UNVERIFIED` and rejects UTC alignment fields.
- Source inspection found no trade/order request calls in the reviewed EA. It contains timer, symbol, rates, account/terminal metadata, and file APIs only.
- Python ingestion parses and validates the CSV without converting the raw bar timestamp into a timezone-aware datetime.

### Runtime acceptance blockers found in code
1. **Latest-bar-only behavior:** for each symbol/timeframe, the EA stores only the last seen bar key/time. If the terminal is offline or the timer misses several closes, it captures only the currently latest shift-1 bar; it does not backfill every missed closed bar. Treat V1.3 as a rolling latest-bar sampler, not a complete historical recorder.
2. **Market Watch scope:** `CaptureMarketWatch()` iterates every visible Market Watch symbol. There is no Forex-only filter or explicit approved symbol allowlist. Do not attach it with unrelated instruments visible if the intended dataset is FX-only.
3. **No Demo-only guard in the EA:** the source does not enforce Demo account mode. The operator must independently confirm the terminal is connected to the intended Demo account before attaching the EA. This does not authorize orders; the reviewed source has no order calls.
4. **Closed-bar claim remains to be observed:** shift 1 is the intended prior bar selection, but the EA's `is_closed=true` label is a code assertion. Verify it empirically on all six timeframes, including quiet feeds, session gaps, and restart behavior.
5. **File-level operational behavior:** one shared CSV is appended for all visible symbols/timeframes in the MT5 Common Files area. The operator must preserve the original raw file and record terminal/server identity; do not edit or normalize it before evidence review.

### Compatibility classifications
| Boundary | Result | Reason |
|---|---|---|
| Raw bar timestamp preservation | COMPATIBLE for raw capture only | Numeric source value is retained; UTC status remains UNVERIFIED |
| Python ingestion | COMPATIBLE for raw evidence only | No timezone conversion; strict raw schema validation |
| Complete bar-history capture | CONFLICT with a full-history/archive requirement | Missed intermediate bars are not backfilled |
| FX-only dataset scope | ADAPTER_REQUIRED | Needs explicit symbol allowlist/filter before FX-only use |
| Demo-only operation | MISSING_SOURCE in EA | No Demo guard; manual terminal verification required |
| Canonical UTC MTF join | CONFLICT / BLOCKED | No trusted UTC admission evidence yet |

These findings do not justify changing the existing V1.3 EA in place. If a complete archive or FX-only capture is required, specify and test a narrow separate adapter/change on an isolated branch after preserving the current raw producer.

## 9. Operator-observed Demo comparison evidence (2026-12-03)

The operator compiled and attached the existing V1.3 EA locally and observed its startup message in the MT5 Experts log. The operator also confirmed the terminal account was Demo. The EA wrote to the MT5 Common Files CSV. Separately, the existing Python read-only monitor successfully returned closed bars and live ticks for `EURUSDm` on M5, M15, M30, H1, H4, and D1. These are operator-provided observations; the raw CSV itself was not attached to this repository change.

### Same-bar comparisons supported by the supplied records

Only comparisons using the same symbol, timeframe, and bar-open timestamp are counted:

| Timeframe | Shared bar-open label | Python observation | Native EA CSV observation | Result |
|---|---|---|---|---|
| M15 | 2026-12-03 21:15 UTC label | O 1.08168, H 1.08181, L 1.08152, C 1.08179, tick volume 198 | Raw epoch 1796332500; same OHLC and tick volume | MATCH |
| M30 | 2026-12-03 21:00 UTC label | O 1.08123, H 1.08181, L 1.08113, C 1.08179, tick volume 534 | Raw epoch 1796331600; same OHLC and tick volume | MATCH |
| H1 | 2026-12-03 20:00 UTC label | O 1.08162, H 1.08166, L 1.08106, C 1.08123, tick volume 1116 | Raw epoch 1796328000; same OHLC and tick volume | MATCH |
| M5 | No shared timestamp in the supplied comparison excerpts | Python excerpt showed 21:35, 21:40, 21:45 | Earlier EA excerpt showed 21:25 and 21:30 | NOT COMPARED |
| H4 | 2026-12-03 16:00 UTC label observed in Python | O 1.08247, H 1.08312, L 1.08095, C 1.08161, tick volume 7413 | No same-bar EA OHLCV row was included in the supplied excerpts | NOT COMPARED |
| D1 | Python showed closed bars dated 2026-11-30, 2026-12-01, 2026-12-02 | Three stable observations; latest shown bar 2026-12-02 | No matching EA OHLCV rows for those exact dates were included in the supplied excerpts | NOT COMPARED |

The Python monitor output was repeated across polling cycles and remained stable within each reported run. This establishes successful read access and repeatability for the shown samples, not full six-timeframe boundary correctness.

### Evidence interpretation and remaining limits

- Three same-bar native-EA/Python comparisons are supported: M15, M30, and H1. These are positive spot checks of raw native epoch labels against the Python API's displayed UTC bar-open labels and matching OHLC/tick-volume values.
- M5 is explicitly not a match yet: the supplied excerpts do not contain a common bar-open timestamp. An earlier assistant statement that M5 was matched was incorrect and is superseded by this timestamp-aligned review.
- H4 and D1 Python reads succeeded, but the supplied excerpts do not contain corresponding native EA OHLCV rows for the exact same bar timestamps; they remain un-compared.
- The displayed UTC labels for native raw epochs are comparison labels derived for review; the CSV contract's `bar_time_utc_status=UNVERIFIED` remains unchanged. Do not change the schema status or treat these spot checks as complete clock-provenance acceptance.
- Host clock synchronization source and uncertainty were not provided. No trusted `retrieved_at_utc` claim is made.
- The user-reported successful EA startup, Demo account, and Python reads do not establish quiet-feed, session-gap, restart, missed-bar recovery, or all-six-timeframe close-boundary behavior.
- Forex-only symbol filtering is still absent; the observed CSV included non-FX instruments (e.g. metals and crypto) as well as FX symbols.
- No Decision Runtime/canonical MTF join, derived feature, backtest, or order execution was enabled.

### Updated gate status after operator observations

| Gate | Status |
|---|---|
| Python read access on M5/M15/M30/H1/H4/D1 | OBSERVED PASS for supplied samples |
| Native EA ↔ Python same-bar spot comparison | PARTIAL PASS (M15/M30/H1 only) |
| M5 same-bar comparison | PENDING |
| H4 same-bar comparison | PENDING |
| D1 same-bar comparison | PENDING |
| Full six-timeframe close-boundary / quiet-feed / restart behavior | PENDING |
| Host clock synchronization and uncertainty | PENDING |
| Forex-only symbol filtering | PENDING |
| Native EA UTC promotion / canonical UTC MTF admission | BLOCKED |
| Decision Runtime integration and trading execution | NOT AUTHORIZED |
