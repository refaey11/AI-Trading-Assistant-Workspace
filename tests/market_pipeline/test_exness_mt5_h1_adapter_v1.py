from __future__ import annotations
import csv, json
from pathlib import Path
import pytest
from market_pipeline.exness_mt5_h1_adapter_v1 import normalize_mt5_h1

HEADER = '<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<SPREAD>\n'
def write(path: Path, rows: list[str]) -> Path:
    path.write_text(HEADER + ''.join(x + '\n' for x in rows), encoding='utf-8')
    return path

def test_normalizes_and_preserves_tick_volume_and_spread_as_raw(tmp_path: Path):
    src=write(tmp_path/'source.csv',['2017.03.01\t08:00\t1.2\t1.21\t1.19\t1.205\t120\t18'])
    out=tmp_path/'normalized.csv'
    m=normalize_mt5_h1(src,out,source_symbol='GBPUSDm',canonical_symbol='GBPUSD')
    row=next(csv.DictReader(out.open(encoding='utf-8')))
    assert row['timestamp']=='2017-03-01T08:00:00+00:00'
    assert row['tick_volume']=='120.0' and row['spread_raw']=='18.0'
    assert row['source_symbol']=='GBPUSDm' and row['canonical_symbol']=='GBPUSD'
    assert m['official_backtest_eligible'] is False and 2016 in m['missing_years']
    saved=json.loads((tmp_path/'normalized.csv.manifest.json').read_text())
    assert saved['tick_volume_semantics']=='RAW_TICK_VOLUME_NOT_REAL_VOLUME'\n    import hashlib\n    assert saved['window'] == '2016-2024'\n    assert saved['normalized_output_sha256'] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_rejects_2025_before_writing_output(tmp_path: Path):
    src=write(tmp_path/'source.csv',['2025.01.01\t00:00\t1.2\t1.21\t1.19\t1.205\t120\t18'])
    with pytest.raises(ValueError,match='OUT_OF_DEVELOPMENT_WINDOW'):
        normalize_mt5_h1(src,tmp_path/'out.csv',source_symbol='GBPUSDm',canonical_symbol='GBPUSD')
    assert not (tmp_path/'out.csv').exists()

def test_rejects_duplicate_and_out_of_order_timestamps(tmp_path: Path):
    dup=write(tmp_path/'dup.csv',['2017.03.01\t08:00\t1.2\t1.21\t1.19\t1.205\t120\t18','2017.03.01\t08:00\t1.2\t1.21\t1.19\t1.205\t120\t18'])
    with pytest.raises(ValueError,match='DUPLICATE_TIMESTAMP'):
        normalize_mt5_h1(dup,tmp_path/'dup-out.csv',source_symbol='GBPUSDm',canonical_symbol='GBPUSD')
    order=write(tmp_path/'order.csv',['2017.03.01\t09:00\t1.2\t1.21\t1.19\t1.205\t120\t18','2017.03.01\t08:00\t1.2\t1.21\t1.19\t1.205\t120\t18'])
    with pytest.raises(ValueError,match='OUT_OF_ORDER_TIMESTAMP'):
        normalize_mt5_h1(order,tmp_path/'order-out.csv',source_symbol='GBPUSDm',canonical_symbol='GBPUSD')

def test_rejects_bad_ohlc_and_negative_tick_volume(tmp_path: Path):
    bad=write(tmp_path/'bad.csv',['2017.03.01\t08:00\t1.2\t1.1\t1.19\t1.205\t120\t18'])
    with pytest.raises(ValueError,match='INVALID_OHLC'):
        normalize_mt5_h1(bad,tmp_path/'bad-out.csv',source_symbol='GBPUSDm',canonical_symbol='GBPUSD')
    neg=write(tmp_path/'neg.csv',['2017.03.01\t08:00\t1.2\t1.21\t1.19\t1.205\t-1\t18'])
    with pytest.raises(ValueError,match='NEGATIVE_TICK_VOLUME'):
        normalize_mt5_h1(neg,tmp_path/'neg-out.csv',source_symbol='GBPUSDm',canonical_symbol='GBPUSD')

def test_rejects_missing_columns(tmp_path: Path):
    src=tmp_path/'missing.csv'; src.write_text('<DATE>\t<TIME>\t<OPEN>\n2017.03.01\t08:00\t1.2\n')
    with pytest.raises(ValueError,match='MT5_EXPORT_SCHEMA_MISMATCH'):
        normalize_mt5_h1(src,tmp_path/'out.csv',source_symbol='GBPUSDm',canonical_symbol='GBPUSD')

def test_rejects_source_output_path_collision(tmp_path: Path):
    src=write(tmp_path/'same.csv',['2017.03.01\\t08:00\\t1.2\\t1.21\\t1.19\\t1.205\\t120\\t18'])
    with pytest.raises(ValueError,match='SOURCE_OUTPUT_PATH_COLLISION'):
        normalize_mt5_h1(src,src,source_symbol='GBPUSDm',canonical_symbol='GBPUSD')


def test_rejects_incomplete_data_row(tmp_path: Path):
    src=tmp_path/'short-row.csv'
    src.write_text(HEADER + '2017.03.01\\t08:00\\t1.2\\t1.21\\t1.19\\t1.205\\t120\\n',encoding='utf-8')
    with pytest.raises(ValueError,match='INVALID_OR_INCOMPLETE_ROW'):
        normalize_mt5_h1(src,tmp_path/'out.csv',source_symbol='GBPUSDm',canonical_symbol='GBPUSD')
    assert not (tmp_path/'out.csv').exists()
