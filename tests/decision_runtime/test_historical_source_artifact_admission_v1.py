import csv, importlib.util
from pathlib import Path
MODULE_PATH=Path(__file__).resolve().parents[2]/"BACKTEST"/"historical_source_artifact_admission_v1.py"
spec=importlib.util.spec_from_file_location("historical_source_artifact_admission_v1",MODULE_PATH)
module=importlib.util.module_from_spec(spec); assert spec and spec.loader; spec.loader.exec_module(module)

def write_csv(path,headers,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=headers); w.writeheader(); w.writerows(rows)

def test_source_audit_only_opens_allowlisted_2016_2024_members(tmp_path):
    for year in range(2016,2025):
        write_csv(tmp_path/f"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_{year}.csv",["timestamp",*module.MTF_FIELDS],[{"timestamp":f"{year}-01-01 00:00:00",**{k:"1" for k in module.MTF_FIELDS}}])
    write_csv(tmp_path/"murphy/MURPHY_2016_2024_FULL_EVIDENCE.csv",["timestamp","status","direction","source_rule_id"],[{"timestamp":"2020-01-01 00:00:00+00:00","status":"PASS","direction":"BULLISH","source_rule_id":"MURPHY_0021"}])
    write_csv(tmp_path/"nison/NISON_2016_2024_FULL_EVIDENCE.csv",["timestamp","rule_id","status","direction"],[{"timestamp":"2020-01-01 00:00:00+00:00","rule_id":"NISON_0001","status":"FAIL","direction":""}])
    (tmp_path/"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2025.csv").write_text("DO_NOT_READ")
    (tmp_path/"source").mkdir(parents=True); (tmp_path/"source/GBPUSD_H1_2016_2025_MASTER.csv").write_text("DO_NOT_READ")
    (tmp_path/"market_state.csv").write_text("DO_NOT_READ")
    result=module.audit_source_dir(tmp_path,verify_hashes=False,strict_expected_rows=False)
    assert result["status"]=="SOURCE_RECOVERED_BUT_NOT_ADMITTED"
    assert result["payload_policy"]["oos_2025_locked"] is True
    assert result["payload_policy"]["excluded_payloads_opened"] is False
    assert "mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2025.csv" in result["payload_policy"]["excluded_members_present_but_not_opened"]
    assert result["summary"]["mtf_rows_2016_2024"]==9

def test_missing_source_member_fails_closed(tmp_path):
    result=module.audit_source_dir(tmp_path,verify_hashes=False,strict_expected_rows=False)
    assert result["status"]=="SOURCE_ARTIFACT_INCOMPLETE"
    assert result["oos_2025_locked"] is True
