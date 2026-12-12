"""Audit the recovered 2016-2024 GitHub Actions source artifact.
Only allowlisted 2016-2024 evidence members are opened. H1 and Market State
are deliberately not opened because their source bundle also contains 2025.
MTF 2025/2026 members are listed but never read.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, re
from collections import Counter
from pathlib import Path

MTF_YEARS = tuple(range(2016, 2025))
MTF_FIELDS = ("M5_trend_regime","M15_trend_regime","M30_trend_regime","H1_trend_regime","H4_trend_regime","D1_trend_regime","mtf_trend_score")
EXPECTED_HASHES = {
"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2016.csv":"677c5d5fc9ce28e4c8067cf08318685e4215e9192c11d6bb0d29b11400a19aca",
"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2017.csv":"b5ceebf0cd5f3a662f0d80d4b4334af714e70d4a07182ed4d064d170153102bd",
"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2018.csv":"3b6aaf581c5d687d7fcabf482ba50e3512094645a93dc03ec802881e4344340b",
"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2019.csv":"c19b23002fa1b3346685fb938346588b54d81f79f16e6429b56c1a20fcf9be9a",
"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2020.csv":"ec2e7beb0ffedae1226ee1f6f4039b89f773102da2075081e707aaccb0562521",
"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2021.csv":"d397ccd36c2720dfc1a00a9173d803d10724ac6bbc0a2d1d735553bdb4c0a856",
"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2022.csv":"6fa1d3a38c7b1141dbfcd547fb6c16db6e3c14a050a76f094298215b8e7617b4",
"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2023.csv":"e4b13a9a23e1728e5381e90f73c1fdaae03c01edee78fd3f42b775593ccb0ef8",
"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2024.csv":"d108d29afde393ff7f68dcece6e3bc19e861673182ce80d88c67a5c8d32ef7dd",
"murphy/MURPHY_2016_2024_FULL_EVIDENCE.csv":"4ecd91b02047d817b5ceeb239e5d76f7d0c8f1c0aefd3de15f38f6bebbd2cfc7",
"nison/NISON_2016_2024_FULL_EVIDENCE.csv":"8487d24664de68ad7947ea66e1686437a46cc1a7a433fff930198d531c990a0e",
}
EXPECTED_ROWS = {"mtf_rows":671601,"murphy_rows":87225,"nison_rows":2428448}

def sha256_file(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def explicit_tz(value):
    return bool(re.search(r"(?:Z|[+-]\d{2}:\d{2})$",value.strip()))

def summarize(path,kind):
    rows=naive=0; ids=set(); statuses=Counter(); blanks=Counter(); nonnumeric=Counter()
    complete_rows=0; first_complete=None; incomplete_after_first=0
    first=last=None
    with path.open("r",encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f); columns=reader.fieldnames or []
        required={"mtf":{"timestamp",*MTF_FIELDS},"murphy":{"timestamp","status","direction","source_rule_id"},"nison":{"timestamp","status","direction","rule_id"}}[kind]
        missing=sorted(required-set(columns))
        if missing: raise ValueError(f"{path}: missing columns {missing}")
        for row in reader:
            row_index=rows; rows+=1; ts=(row.get("timestamp") or "").strip()
            if ts and not explicit_tz(ts): naive+=1
            if first is None:first=ts
            last=ts
            if kind=="mtf":
                row_complete=True
                for field in MTF_FIELDS:
                    raw=(row.get(field) or "").strip()
                    if not raw:
                        blanks[field]+=1; row_complete=False
                    else:
                        try:
                            value=float(raw)
                            if not math.isfinite(value): nonnumeric[field]+=1; row_complete=False
                        except (TypeError,ValueError):
                            nonnumeric[field]+=1; row_complete=False
                if row_complete:
                    complete_rows+=1
                    if first_complete is None:first_complete=row_index
                elif first_complete is not None:
                    incomplete_after_first+=1
            elif kind=="murphy":
                ids.update(x.strip() for x in (row.get("source_rule_id") or "").split("|") if x.strip())
                if row.get("status"):statuses[row["status"].strip()]+=1
            else:
                if row.get("rule_id"):ids.add(row["rule_id"].strip())
                if row.get("status"):statuses[row["status"].strip()]+=1
    return {
      "rows":rows,"naive_timestamps":naive,
      "distinct_rule_ids":len(ids) if kind!="mtf" else None,
      "rule_ids":sorted(ids) if kind!="mtf" else None,
      "status_counts":dict(statuses) if kind!="mtf" else None,
      "blank_fields":dict(blanks) if kind=="mtf" else None,
      "nonnumeric_fields":dict(nonnumeric) if kind=="mtf" else None,
      "columns_present":{x:x in columns for x in MTF_FIELDS} if kind=="mtf" else None,
      "complete_rows":complete_rows if kind=="mtf" else None,
      "first_complete_row_index":first_complete if kind=="mtf" else None,
      "incomplete_rows_after_first_complete":incomplete_after_first if kind=="mtf" else None,
      "leading_warmup_only":(first_complete is not None and incomplete_after_first==0) if kind=="mtf" else None,
      "first_timestamp":first,"last_timestamp":last
    }

def audit_source_dir(source_dir,verify_hashes=True,strict_expected_rows=True):
    root=source_dir.resolve()
    safe=[*(f"mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_{y}.csv" for y in MTF_YEARS),"murphy/MURPHY_2016_2024_FULL_EVIDENCE.csv","nison/NISON_2016_2024_FULL_EVIDENCE.csv"]
    excluded=["source/GBPUSD_H1_2016_2025_MASTER.csv","market_state.csv","mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2025.csv","mtf/extracted/GBPUSD_M5_MTF_ALIGNMENT_2026.csv"]
    present={str(p.relative_to(root)).replace("\\","/") for p in root.rglob("*") if p.is_file()}
    missing=[x for x in safe if x not in present]
    if missing:
        return {"audit":"historical_source_artifact_admission_v1","status":"SOURCE_ARTIFACT_INCOMPLETE","safe_members_missing":missing,"oos_2025_locked":True,"payload_policy":"Only 2016-2024 MTF, Murphy, and Nison allowlisted members may be opened."}
    payloads={}; mismatches=[]
    for name in safe:
        path=root/name; digest=sha256_file(path); expected=EXPECTED_HASHES.get(name)
        if verify_hashes and expected and digest!=expected:mismatches.append(name)
        kind="mtf" if name.startswith("mtf/") else ("murphy" if name.startswith("murphy/") else "nison")
        payloads[name]={"bytes":path.stat().st_size,"sha256":digest,**summarize(path,kind)}
    mtf_rows=sum(payloads[x]["rows"] for x in safe if x.startswith("mtf/"))
    murphy=payloads["murphy/MURPHY_2016_2024_FULL_EVIDENCE.csv"]; nison=payloads["nison/NISON_2016_2024_FULL_EVIDENCE.csv"]
    counts_match=mtf_rows==EXPECTED_ROWS["mtf_rows"] and murphy["rows"]==EXPECTED_ROWS["murphy_rows"] and nison["rows"]==EXPECTED_ROWS["nison_rows"]
    status="SOURCE_ROW_COUNT_MISMATCH" if strict_expected_rows and not counts_match else ("SOURCE_HASH_MISMATCH" if mismatches else "PENDING_MTF_NUMERIC_CHECK")
    mtf_naive=sum(payloads[x]["naive_timestamps"] for x in safe if x.startswith("mtf/"))
    mtf_blanks=sum(sum((payloads[x]["blank_fields"] or {}).values()) for x in safe if x.startswith("mtf/"))
    mtf_nonnumeric=sum(sum((payloads[x]["nonnumeric_fields"] or {}).values()) for x in safe if x.startswith("mtf/"))
    mtf_complete_rows=sum(payloads[x]["complete_rows"] or 0 for x in safe if x.startswith("mtf/"))
    mtf_incomplete_after_first=sum(payloads[x]["incomplete_rows_after_first_complete"] or 0 for x in safe if x.startswith("mtf/"))
    if status=="PENDING_MTF_NUMERIC_CHECK":
        status="SOURCE_NUMERIC_TOKEN_FAILURE" if mtf_nonnumeric else "SOURCE_RECOVERED_BUT_NOT_ADMITTED"
    return {
      "audit":"historical_source_artifact_admission_v1","status":status,
      "source_artifact":{"workflow_run_id":35806971916,"workflow_run_url":"https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/35806971916","source_commit":"333795a0a135317619af69fd11f191db595e86a7","artifact_id":10728885030,"artifact_name":"governed-78-rule-development-backtest","artifact_size_bytes":150865980,"artifact_expiry":"2026-12-22T01:36:15Z","external_revision_binding":"UNVERIFIED"},
      "payload_policy":{"development_window":"2016-2024","oos_2025_locked":True,"safe_members_opened":safe,"excluded_members_present_but_not_opened":[x for x in excluded if x in present],"excluded_payloads_opened":False},
      "source_payloads":payloads,
      "summary":{"mtf_rows_2016_2024":mtf_rows,"mtf_naive_timestamps":mtf_naive,"mtf_blank_values_across_seven_fields":mtf_blanks,"mtf_nonnumeric_or_nonfinite_values":mtf_nonnumeric,"mtf_complete_rows":mtf_complete_rows,"mtf_incomplete_rows_after_first_complete":mtf_incomplete_after_first,"mtf_missing_values_are_leading_warmup_only":mtf_incomplete_after_first==0,"murphy_rows":murphy["rows"],"murphy_distinct_rule_ids":len(murphy["rule_ids"] or []),"murphy_rule_ids":murphy["rule_ids"],"murphy_naive_timestamps":murphy["naive_timestamps"],"nison_rows":nison["rows"],"nison_distinct_rule_ids":len(nison["rule_ids"] or []),"nison_naive_timestamps":nison["naive_timestamps"],"expected_row_counts_match":counts_match,"hash_mismatches":mismatches},
      "admission_blockers":["MTF timestamps are timezone-naive; do not localize or infer UTC.","MTF seven-field producer/formula semantics remain unresolved; do not recode, average, or impute.","Murphy evidence contains only 7 of 34 expected rule IDs and has mixed timestamp semantics.","H1 and Market State members were not opened because the source bundle includes 2025.","Full Historical Context and Historical Outcome source CSVs are not in this artifact.","The artifact was acquired by path; exact immutable external revision binding remains unverified."],
      "decision":"DO_NOT_RUN_FULL_DECISION_BRAIN_BACKTEST","legacy_runner_executed":False,"2025_payloads_opened":False
    }

def main():
    p=argparse.ArgumentParser(); p.add_argument("--source-dir",type=Path,required=True); p.add_argument("--output",type=Path,required=True); p.add_argument("--skip-known-hash-check",action="store_true"); p.add_argument("--allow-noncanonical-row-counts",action="store_true"); a=p.parse_args()
    result=audit_source_dir(a.source_dir,not a.skip_known_hash_check,not a.allow_noncanonical_row_counts)
    a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(result,indent=2),encoding="utf-8"); print(json.dumps(result,indent=2))
    return 0 if result["status"]=="SOURCE_RECOVERED_BUT_NOT_ADMITTED" else 1
if __name__=="__main__": raise SystemExit(main())
