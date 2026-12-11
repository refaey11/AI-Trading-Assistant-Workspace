from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import numpy as np
import pandas as pd
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile

ASSET = "MTF_ALIGNMENT_GBPUSD_V1.zip"
EXPECTED_SIZE = 80293251
EXPECTED_SHA256 = "f2149e7d3051ea0c5b205a82ae9e187b2eac292bafbac1cd2db512f0e902ed53"
YEAR_PATTERN = re.compile(r"GBPUSD_M5_MTF_ALIGNMENT_(201[6-9]|202[0-4])\.csv$")
ARCHIVE_PATH = Path("mtf-source") / ASSET
OUT = Path("mtf-source-qa")
GATE_PATH = Path("BACKTEST/mtf_source_contract_gate_v1.py")


def allowed_member(name: str) -> bool:
    return YEAR_PATTERN.search(Path(name).name) is not None and "2025" not in name and "2026" not in name


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_gate():
    spec = importlib.util.spec_from_file_location("mtf_source_contract_gate", GATE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def complete_row_mask(frame, required):
    mask = pd.Series(True, index=frame.index)
    for field in required:
        if field not in frame.columns:
            return pd.Series(False, index=frame.index)
        numeric = pd.to_numeric(frame[field], errors="coerce")
        mask &= numeric.notna() & np.isfinite(numeric)
    return mask


def main() -> None:
    actual_size = ARCHIVE_PATH.stat().st_size
    actual_hash = sha256_file(ARCHIVE_PATH)
    if actual_size != EXPECTED_SIZE or actual_hash != EXPECTED_SHA256:
        raise SystemExit("MTF_ALIGNMENT_GBPUSD_V1 release asset size/SHA-256 mismatch")

    OUT.mkdir(parents=True, exist_ok=True)
    gate = load_gate()
    results = []
    with ZipFile(ARCHIVE_PATH) as archive:
        selected = [info for info in archive.infolist() if allowed_member(info.filename)]
        expected_years = {str(year) for year in range(2016, 2025)}
        found_years = {
            YEAR_PATTERN.search(Path(info.filename).name).group(1)
            for info in selected
        }
        if found_years != expected_years:
            raise SystemExit(f"Expected only nine 2016-2024 annual members; found {sorted(found_years)}")
        with tempfile.TemporaryDirectory(prefix="mtf-2016-2024-") as tmp:
            root = Path(tmp)
            for info in sorted(selected, key=lambda x: x.filename):
                target = root / Path(info.filename).name
                with archive.open(info) as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst, length=1024 * 1024)
                year = int(YEAR_PATTERN.search(Path(info.filename).name).group(1))
                frame = pd.read_csv(target, low_memory=False)
                field_stats = {}
                for field in gate.REQUIRED:
                    if field not in frame.columns:
                        field_stats[field] = {"present": False, "rows": len(frame), "missing": len(frame), "nonnumeric": 0, "infinite": 0}
                        continue
                    raw = frame[field]
                    numeric = pd.to_numeric(raw, errors="coerce")
                    blank = raw.isna() | raw.astype("string").str.strip().eq("")
                    nonnumeric = numeric.isna() & ~blank
                    infinite = numeric.isin([float("inf"), float("-inf")])
                    field_stats[field] = {
                        "present": True,
                        "rows": len(frame),
                        "missing": int(blank.sum()),
                        "nonnumeric": int(nonnumeric.sum()),
                        "infinite": int(infinite.sum()),
                        "finite_numeric": int((numeric.notna() & ~infinite).sum()),
                    }
                result = {
                    "member": info.filename,
                    "member_size": info.file_size,
                    "year": year,
                    "rows": int(len(frame)),
                    "columns": int(len(frame.columns)),
                    "required_field_qa": field_stats,
                }
                complete = complete_row_mask(frame, gate.REQUIRED)
                first_complete = int(np.flatnonzero(complete.to_numpy())[0]) if complete.any() else None
                incomplete_after_first = int((~complete.iloc[first_complete:]).sum()) if first_complete is not None else int(len(frame))
                result["complete_rows"] = int(complete.sum())
                result["excluded_incomplete_rows"] = int((~complete).sum())
                result["first_complete_row_index"] = first_complete
                result["incomplete_rows_after_first_complete"] = incomplete_after_first
                result["leading_warmup_only"] = bool(complete.any() and incomplete_after_first == 0)
                if complete.any():
                    complete_path = target.with_name(target.stem + "_complete_only.csv")
                    frame.loc[complete].to_csv(complete_path, index=False)
                    try:
                        complete_gate = gate.inspect(complete_path)
                        result["complete_row_gate_status"] = "PASS"
                        result["complete_row_gate"] = complete_gate
                    except SystemExit as exc:
                        result["complete_row_gate_status"] = "BLOCKED"
                        result["complete_row_gate_reason"] = str(exc)
                    complete_path.unlink(missing_ok=True)
                else:
                    result["complete_row_gate_status"] = "NO_COMPLETE_ROWS"
                try:
                    gate_result = gate.inspect(target)
                    result.update(gate_result)
                    result["status"] = "PASS"
                except SystemExit as exc:
                    result["status"] = "BLOCKED"
                    result["reason"] = str(exc)
                results.append(result)
                target.unlink(missing_ok=True)

    report = {
        "asset": ASSET,
        "size": actual_size,
        "sha256": actual_hash,
        "asset_hash_verified": True,
        "years_selected": list(range(2016, 2025)),
        "2025_or_later_members_opened": False,
        "raw_csv_rows_saved": False,
        "source_producer_code_in_archive": False,
        "required_fields": list(gate.REQUIRED),
        "annual_results": results,
        "all_nine_annual_files_pass": len(results) == 9 and all(x["status"] == "PASS" for x in results),
        "scope": "2016-2024 development data only; 2025 OOS remains untouched",
    }
    (OUT / "mtf_alignment_2016_2024_qa.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "asset_hash_verified": True,
        "annual_files": len(results),
        "passed": sum(x["status"] == "PASS" for x in results),
        "blocked": [x for x in results if x["status"] != "PASS"],
        "rows_by_year": [{"year": x.get("year"), "rows": x.get("rows"), "min_timestamp": x.get("min_timestamp"), "max_timestamp": x.get("max_timestamp")} for x in results],
    }, indent=2))


if __name__ == "__main__":
    main()
