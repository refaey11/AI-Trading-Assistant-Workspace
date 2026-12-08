from __future__ import annotations

"""Strict normalizer for Exness MT5 H1 exports; not a backtest authorization."""

import argparse, csv, hashlib, json
from datetime import datetime, timezone
from pathlib import Path

REQUIRED = {'<DATE>', '<TIME>', '<OPEN>', '<HIGH>', '<LOW>', '<CLOSE>', '<TICKVOL>', '<SPREAD>'}


def normalize_mt5_h1(source: Path, output: Path, *, source_symbol: str, canonical_symbol: str) -> dict:
    source_path = source.resolve()
    output_path = output.resolve()
    manifest_path = output.with_suffix(output.suffix + '.manifest.json').resolve()
    if source_path == output_path or source_path == manifest_path:
        raise ValueError('SOURCE_OUTPUT_PATH_COLLISION')
    if not source_symbol.strip() or not canonical_symbol.strip():
        raise ValueError('EMPTY_SYMBOL_MAPPING')
    if not source.is_file():
        raise FileNotFoundError(source)
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    sample = raw[:8192].decode('utf-8-sig')
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters='\t,;').delimiter
    except csv.Error:
        delimiter = '\t' if '\t' in sample else ','
    rows, years, previous = [], set(), None
    with source.open('r', encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        missing = sorted(REQUIRED - set(reader.fieldnames or []))
        if missing:
            raise ValueError(f'MT5_EXPORT_SCHEMA_MISMATCH missing={missing}')
        for line, row in enumerate(reader, start=2):
            if None in row or any(row.get(key) is None or not row[key].strip() for key in REQUIRED):
                raise ValueError(f'INVALID_OR_INCOMPLETE_ROW line={line}')
            raw_ts = f"{row['<DATE>'].strip()} {row['<TIME>'].strip()}"
            ts = None
            for fmt in ('%Y.%m.%d %H:%M', '%Y-%m-%d %H:%M', '%Y.%m.%d %H:%M:%S', '%Y-%m-%d %H:%M:%S'):
                try:
                    ts = datetime.strptime(raw_ts, fmt).replace(tzinfo=timezone.utc)
                    break
                except ValueError:
                    continue
            if ts is None:
                raise ValueError(f'UNSUPPORTED_MT5_TIMESTAMP line={line} value={raw_ts}')
            if ts.year < 2016 or ts.year > 2024:
                raise ValueError(f'OUT_OF_DEVELOPMENT_WINDOW line={line} timestamp={ts.isoformat()}')
            if previous is not None and ts <= previous:
                kind = 'DUPLICATE' if ts == previous else 'OUT_OF_ORDER'
                raise ValueError(f'{kind}_TIMESTAMP line={line} timestamp={ts.isoformat()}')
            previous = ts
            vals = {}
            for key in ('<OPEN>', '<HIGH>', '<LOW>', '<CLOSE>', '<TICKVOL>', '<SPREAD>'):
                try:
                    value = float(row[key])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f'INVALID_NUMERIC_FIELD line={line} field={key}') from exc
                if not (float('-inf') < value < float('inf')):
                    raise ValueError(f'NON_FINITE_NUMERIC_FIELD line={line} field={key}')
                vals[key] = value
            o, h, low, c = (vals[k] for k in ('<OPEN>', '<HIGH>', '<LOW>', '<CLOSE>'))
            if min(o, h, low, c) <= 0 or h < max(o, c, low) or low > min(o, c, h):
                raise ValueError(f'INVALID_OHLC line={line}')
            if vals['<TICKVOL>'] < 0:
                raise ValueError(f'NEGATIVE_TICK_VOLUME line={line}')
            years.add(ts.year)
            rows.append({'timestamp': ts.isoformat(), 'open': o, 'high': h, 'low': low, 'close': c,
                         'tick_volume': vals['<TICKVOL>'], 'spread_raw': vals['<SPREAD>'],
                         'source_symbol': source_symbol, 'canonical_symbol': canonical_symbol})
    if not rows:
        raise ValueError('EMPTY_MT5_EXPORT')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    expected = set(range(2016, 2025))
    manifest = {'adapter': 'EXNESS_MT5_H1_NORMALIZER_V1', 'source_file': source.name, 'source_sha256': digest,
        'source_symbol': source_symbol, 'canonical_symbol': canonical_symbol, 'time_interpretation': 'UTC',\n        'window': '2016-2024', 'normalized_output_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
        'source_timestamp_timezone_metadata': 'NAIVE; UTC IS AN EXPLICIT ADAPTER ASSUMPTION',
        'rows': len(rows), 'first_timestamp': rows[0]['timestamp'], 'last_timestamp': rows[-1]['timestamp'],
        'years_present': sorted(years), 'missing_years': sorted(expected - years),
        'tick_volume_semantics': 'RAW_TICK_VOLUME_NOT_REAL_VOLUME',
        'spread_semantics': 'RAW_UNITS_UNVERIFIED_NOT_VERIFIED_COST',
        'official_backtest_eligible': False, 'research_eligibility': 'SOURCE_QA_ONLY_PENDING_REVIEW',
        'limitations': ['No broker-side completeness proof', 'No missing-bar repair', 'No symbol-spec verification',
                        'No inference of real volume or spread units', 'No tuning or performance claims authorized']}
    output.with_suffix(output.suffix + '.manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return manifest


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--source-symbol', required=True)
    p.add_argument('--canonical-symbol', required=True)
    a = p.parse_args()
    print(json.dumps(normalize_mt5_h1(a.source, a.output, source_symbol=a.source_symbol, canonical_symbol=a.canonical_symbol), indent=2))


if __name__ == '__main__':
    main()
