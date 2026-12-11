from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import stat
from datetime import datetime
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

PARTS = [
    ("GBPUSD_RULE_EVALUATOR_V2_WORKSPACE_PART_01_OF_03.zip.part", 199229440, "5dff20dd3fe0a32f21d98505f99b21e2871b3b3c378d1fc0ba963490c5adf5d8"),
    ("GBPUSD_RULE_EVALUATOR_V2_WORKSPACE_PART_02_OF_03.zip.part", 199229440, "61585c116d1827ef5cecf62efcadc925a88238b3896bd083a53941ec8a33a703"),
    ("GBPUSD_RULE_EVALUATOR_V2_WORKSPACE_PART_03_OF_03.zip.part", 199219966, "6e383288699b3ec63b990863032500c37e52c365c3f81155070fc94ba68278f8"),
]
SOURCE_EXTENSIONS = {".py", ".md", ".rst", ".yaml", ".yml", ".toml", ".ini", ".cfg"}
JSON_NAME_MARKERS = ("CONTRACT", "SPEC", "MANIFEST", "POLICY", "RULE_TO_MTF", "TIMEFRAME_MAPPING", "DYNAMIC_MTF", "VOLUME_CONFIRMATION")
MAX_MEMBER_BYTES = 2 * 1024 * 1024
MAX_EXTRACTED_FILES = 120
WORK = Path("workspace-archive-audit")
PART_DIR = WORK / "parts"
OUT = Path("workspace-source-only")
ARCHIVE = WORK / "GBPUSD_RULE_EVALUATOR_V2_WORKSPACE.zip"
VOLUME_FILES = [
    "VOLUME_CONFIRMATION_V2_OUTPUT/GBPUSD_M5_VOLUME_CONTEXT_2020_2024.csv",
    "VOLUME_CONFIRMATION_V2_OUTPUT/GBPUSD_M15_VOLUME_CONTEXT_2020_2024.csv",
    "VOLUME_CONFIRMATION_V2_OUTPUT/GBPUSD_M30_VOLUME_CONTEXT_2020_2024.csv",
    "VOLUME_CONFIRMATION_V2_OUTPUT/GBPUSD_H1_VOLUME_CONTEXT_2020_2024.csv",
    "VOLUME_CONFIRMATION_V2_OUTPUT/GBPUSD_H4_VOLUME_CONTEXT_2020_2024.csv",
    "VOLUME_CONFIRMATION_V2_OUTPUT/GBPUSD_D1_VOLUME_CONTEXT_2020_2024.csv",
]


def hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_path(name: str) -> bool:
    p = PurePosixPath(name)
    if p.is_absolute() or not p.parts or ".." in p.parts:
        return False
    if any(part.startswith(".") for part in p.parts):
        return False
    if any("2025" in part or "2026" in part for part in p.parts):
        return False
    return True


def should_extract(name: str, size: int, mode: int) -> tuple[bool, str]:
    p = PurePosixPath(name)
    suffix = p.suffix.lower()
    if not safe_path(name):
        return False, "SKIP_UNSAFE_OR_OOS_PATH"
    if stat.S_ISLNK(mode):
        return False, "SKIP_SYMLINK"
    if suffix in {".csv", ".gz", ".parquet", ".feather", ".arrow", ".db", ".sqlite", ".pkl", ".pickle", ".joblib", ".npy", ".npz", ".bin", ".onnx", ".pt", ".pth", ".zip", ".7z", ".rar"}:
        return False, "SKIP_MARKET_DATA_OR_BINARY"
    if size > MAX_MEMBER_BYTES:
        return False, "SKIP_OVERSIZE_MEMBER"
    if suffix in SOURCE_EXTENSIONS:
        return True, "EXTRACT_SOURCE_OR_DOCUMENT"
    if suffix == ".json" and any(marker in p.name.upper() for marker in JSON_NAME_MARKERS):
        return True, "EXTRACT_CONTRACT_OR_SPEC"
    if suffix == ".txt" and p.name.upper() in {"README.TXT", "CHANGELOG.TXT"}:
        return True, "EXTRACT_TEXT_DOCUMENT"
    return False, "SKIP_NON_SOURCE_OR_DATA_MEMBER"



def _parse_timestamp(value: str) -> datetime | None:
    text = (value or "").strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def audit_volume_csv(zf: ZipFile, member: str) -> dict:
    """Stream only the explicitly named 2020-2024 volume outputs; never save raw rows."""
    info = zf.getinfo(member)
    if info.file_size > 60 * 1024 * 1024:
        return {"member": member, "status": "BLOCKED_OVERSIZE"}
    result = {
        "member": member, "status": "PASS", "file_size": info.file_size,
        "rows": 0, "invalid_timestamps": 0, "out_of_window_timestamps": 0,
        "pre_window_seed_rows": 0, "post_window_rows": 0,
        "duplicate_timestamps": 0, "out_of_order_timestamps": 0,
        "timezone_missing_rows": 0, "positive_volume_rows": 0,
        "zero_or_negative_volume_rows": 0, "missing_or_invalid_volume_rows": 0,
        "volume_direction_counts": {}, "volume_change_available_counts": {},
        "m1_count_min": None, "m1_count_max": None, "source_timeframe_values": [],
        "first_timestamp": None, "last_timestamp": None,
    }
    seen = set()
    previous = None
    sources = set()
    with zf.open(info) as raw:
        text = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
        reader = csv.DictReader(text)
        fields = set(reader.fieldnames or [])
        result["columns"] = list(reader.fieldnames or [])
        required = {"volume", "previous_volume", "volume_direction", "volume_change_available", "volume_ratio_to_previous", "m1_count", "source_timeframe"}
        missing = sorted(required - fields)
        if missing:
            result["status"] = "BLOCKED_SCHEMA"
            result["missing_columns"] = missing
            return result
        timestamp_field = "bar_close_timestamp" if "bar_close_timestamp" in fields else ("timestamp" if "timestamp" in fields else None)
        if timestamp_field is None or "volume" not in fields:
            result["status"] = "BLOCKED_SCHEMA"
            result["missing_columns"] = ["bar_close_timestamp_or_timestamp"] if timestamp_field is None else []
            if "volume" not in fields:
                result["missing_columns"].append("volume")
            return result
        for row in reader:
            result["rows"] += 1
            stamp = _parse_timestamp(row.get(timestamp_field, ""))
            if stamp is None:
                result["invalid_timestamps"] += 1
                continue
            if stamp.year < 2020:
                result["out_of_window_timestamps"] += 1
                result["pre_window_seed_rows"] += 1
                continue
            if stamp.year > 2024:
                result["out_of_window_timestamps"] += 1
                result["post_window_rows"] += 1
                continue
            if stamp.tzinfo is None or stamp.utcoffset() is None:
                result["timezone_missing_rows"] += 1
            if stamp in seen:
                result["duplicate_timestamps"] += 1
            seen.add(stamp)
            if previous is not None and stamp < previous:
                result["out_of_order_timestamps"] += 1
            previous = stamp
            iso = stamp.isoformat()
            if result["first_timestamp"] is None:
                result["first_timestamp"] = iso
            result["last_timestamp"] = iso
            try:
                volume = float(row.get("volume", ""))
                if volume > 0:
                    result["positive_volume_rows"] += 1
                else:
                    result["zero_or_negative_volume_rows"] += 1
            except (TypeError, ValueError):
                result["missing_or_invalid_volume_rows"] += 1
            direction = str(row.get("volume_direction", "NOT_PRESENT")).strip().upper()
            result["volume_direction_counts"][direction] = result["volume_direction_counts"].get(direction, 0) + 1
            available = str(row.get("volume_change_available", "NOT_PRESENT")).strip().upper()
            result["volume_change_available_counts"][available] = result["volume_change_available_counts"].get(available, 0) + 1
            try:
                m1_count = int(float(row.get("m1_count", "")))
                result["m1_count_min"] = m1_count if result["m1_count_min"] is None else min(result["m1_count_min"], m1_count)
                result["m1_count_max"] = m1_count if result["m1_count_max"] is None else max(result["m1_count_max"], m1_count)
            except (TypeError, ValueError):
                result["missing_or_invalid_volume_rows"] += 1
            source = str(row.get("source_timeframe", "NOT_PRESENT")).strip()
            sources.add(source)
    result["source_timeframe_values"] = sorted(sources)
    if result["post_window_rows"]:
        result["status"] = "BLOCKED_OOS_CONTAMINATION"
    elif (result["invalid_timestamps"] or result["duplicate_timestamps"] or
          result["out_of_order_timestamps"] or result["timezone_missing_rows"]):
        result["status"] = "NEEDS_REVIEW"
    elif result["pre_window_seed_rows"]:
        result["status"] = "SOURCE_QA_ONLY_PREWINDOW_SEED_EXCLUDED"
    return result


def audit_volume_outputs(zf: ZipFile) -> dict:
    contract_path = OUT / "VOLUME_CONFIRMATION_V2_OUTPUT" / "VOLUME_CONFIRMATION_BUILD_CONTRACT_V2.json"
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    contract_ok = (
        contract.get("years_used") == "2020-2024"
        and contract.get("2025_used") is False
        and "sum of M1 volume" in str(contract.get("aggregation", ""))
        and set(contract.get("timeframes", [])) == {"M5", "M15", "M30", "H1", "H4", "D1"}
    )
    files = [audit_volume_csv(zf, member) for member in VOLUME_FILES]
    return {
        "contract_status": "PASS" if contract_ok else "CONFLICT",
        "contract": contract,
        "files": files,
        "all_six_timeframes_present": len(files) == 6,
        "all_files_pass": all(x["status"] == "PASS" for x in files),
        "producer_python_source_found_in_archive": any(
            x.filename.lower().endswith(".py") and "volume" in x.filename.lower()
            for x in zf.infolist()
        ),
        "raw_csv_rows_saved_to_artifact": False,
        "scope": "2020-2024 only; 2025 market values are not used",
    }


def main() -> None:
    PART_DIR.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    part_results = []
    with ARCHIVE.open("wb") as combined:
        for name, expected_size, expected_hash in PARTS:
            path = PART_DIR / name
            if not path.exists():
                raise FileNotFoundError(f"Missing GitHub release part: {name}")
            actual_size = path.stat().st_size
            actual_hash = hash_file(path)
            if actual_size != expected_size:
                raise ValueError(f"Size mismatch for {name}: {actual_size} != {expected_size}")
            if actual_hash != expected_hash:
                raise ValueError(f"SHA-256 mismatch for {name}")
            with path.open("rb") as source:
                shutil.copyfileobj(source, combined, length=4 * 1024 * 1024)
            part_results.append({"name": name, "size": actual_size, "sha256": actual_hash, "verified": True})

    archive_size = ARCHIVE.stat().st_size
    inventory = []
    extracted = []
    volume_report = None
    with ZipFile(ARCHIVE) as zf:
        for info in zf.infolist():
            mode = info.external_attr >> 16
            allowed, action = should_extract(info.filename, info.file_size, mode)
            record = {"path": info.filename, "size": info.file_size, "action": action}
            inventory.append(record)
            if not allowed or info.is_dir() or len(extracted) >= MAX_EXTRACTED_FILES:
                if allowed and len(extracted) >= MAX_EXTRACTED_FILES:
                    record["action"] = "SKIP_FILE_LIMIT"
                continue
            target = OUT.joinpath(*PurePosixPath(info.filename).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
            extracted.append({"path": str(target), "archive_member": info.filename, "size": info.file_size})
        volume_report = audit_volume_outputs(zf)

    report = {
        "source": "GitHub release workspace-v1",
        "parts": part_results,
        "archive_size_bytes": archive_size,
        "zip_members_inventoried": len(inventory),
        "source_documents_extracted": len(extracted),
        "market_data_csv_parquet_gz_payloads_opened": False,
        "binary_models_databases_opened": False,
        "2025_or_later_market_data_payloads_opened": False,
        "year_labeled_oos_paths_extracted": False,
        "members": inventory,
        "extracted": extracted,
        "volume_2020_2024_qa": volume_report,
    }
    (OUT / "workspace_source_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    Path("workspace-volume-qa").mkdir(exist_ok=True)
    Path("workspace-volume-qa/volume_2020_2024_qa.json").write_text(json.dumps(volume_report, indent=2), encoding="utf-8")
    lines = [
        "# GitHub Workspace Archive — Source-Only Recovery",
        "",
        f"- Reconstructed archive bytes: {archive_size}",
        f"- ZIP members inventoried: {len(inventory)}",
        f"- Source/docs extracted: {len(extracted)}",
        "- Market CSV/Parquet/GZ payloads opened: NO",
        "- Binary models/databases opened: NO",
        "- 2025+ market-data payloads opened: NO",
        "- 2025+ path members extracted: NO",
        "",
        "## Verified GitHub release parts",
    ]
    for part in part_results:
        lines.append(f"- {part['name']} — {part['size']} bytes — SHA-256 {part['sha256']} — VERIFIED")
    lines += ["", "## Extracted source/docs"]
    lines += [f"- {item['archive_member']} ({item['size']} bytes)" for item in extracted]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "parts_verified": len(part_results),
        "archive_size_bytes": archive_size,
        "zip_members_inventoried": len(inventory),
        "source_documents_extracted": len(extracted),
        "volume_files": [{"member": x["member"], "status": x["status"], "rows": x.get("rows"), "positive_volume_rows": x.get("positive_volume_rows"), "zero_or_negative_volume_rows": x.get("zero_or_negative_volume_rows"), "timestamp_range": [x.get("first_timestamp"), x.get("last_timestamp")]} for x in (volume_report or {}).get("files", [])],
        "extracted_members": [x["archive_member"] for x in extracted],
    }, indent=2))


if __name__ == "__main__":
    main()
