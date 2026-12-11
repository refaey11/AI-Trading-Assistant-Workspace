from __future__ import annotations

import hashlib
import json
import shutil
import stat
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
    }
    (OUT / "workspace_source_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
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
        "extracted_members": [x["archive_member"] for x in extracted],
    }, indent=2))


if __name__ == "__main__":
    main()
