from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path("release-archives")
OUT = Path("source-audit")
ALLOWED = {".py", ".md", ".rst", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".txt"}
MAX_MEMBER_BYTES = 2 * 1024 * 1024
MAX_FILES_PER_ARCHIVE = 80
ASSETS = [
    "MURPHY_REFRESH_V1.2.zip",
    "MURPHY_EVALUATORS_V1.2.zip",
    "AI_Trading_Assistant_NISON_CANDLE_CONFIRMATION_V1.zip",
    "AI_Trading_Assistant_NISON_CONTEXT_ENGINE_V1.zip",
    "AI_Trading_Assistant_MARKET_STATE_READER_V1.zip",
    "AI_Trading_Assistant_MULTI_TIMEFRAME_READER_V1.zip",
    "AI_Trading_Assistant_HISTORICAL_CONTEXT_MEMORY_V1.zip",
    "AI_Trading_Assistant_HISTORICAL_OUTCOME_MEMORY_V1.zip",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_member(name: str) -> bool:
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        return False
    if any(part.startswith(".") for part in p.parts):
        return False
    if any(part.isdigit() and len(part) == 4 and int(part) >= 2025 for part in p.parts):
        return False
    if any("2025" in part or "2026" in part for part in p.parts):
        return False
    return True


def audit_archive(path: Path) -> dict:
    item = {"archive": path.name, "sha256": sha256(path), "members": [], "extracted": []}
    destination = OUT / path.stem
    with ZipFile(path) as archive:
        for info in archive.infolist():
            name = info.filename
            suffix = PurePosixPath(name).suffix.lower()
            record = {"path": name, "size": info.file_size}
            if info.is_dir():
                record["action"] = "DIRECTORY"
            elif not safe_member(name):
                record["action"] = "SKIP_UNSAFE_OR_OOS_PATH"
            elif suffix in {".csv", ".gz", ".parquet", ".feather", ".arrow", ".db", ".sqlite", ".pkl", ".pickle", ".joblib", ".npy", ".npz", ".bin", ".onnx", ".pt", ".pth", ".zip", ".7z", ".rar"}:
                record["action"] = "SKIP_MARKET_DATA_OR_BINARY"
            elif suffix == ".json" and not any(token in PurePosixPath(name).name.upper() for token in ("CONTRACT", "SPEC", "MANIFEST")):
                record["action"] = "SKIP_RUNTIME_SNAPSHOT_OR_DATA_JSON"
            elif suffix not in ALLOWED:
                record["action"] = "SKIP_UNSUPPORTED_TYPE"
            elif info.file_size > MAX_MEMBER_BYTES:
                record["action"] = "SKIP_OVERSIZE_TEXT"
            elif len(item["extracted"]) >= MAX_FILES_PER_ARCHIVE:
                record["action"] = "SKIP_FILE_LIMIT"
            else:
                target = destination.joinpath(*PurePosixPath(name).parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, target.open("wb") as sink:
                    sink.write(source.read(MAX_MEMBER_BYTES + 1))
                item["extracted"].append(str(target))
                record["action"] = "EXTRACT_SOURCE_OR_DOCUMENT"
            item["members"].append(record)
    return item


def main() -> None:
    OUT.mkdir(exist_ok=True)
    report = {
        "policy": "GITHUB_RELEASE_SOURCE_ONLY_AUDIT",
        "market_data_csv_parquet_payloads_opened": False,
        "binary_models_or_databases_opened": False,
        "year_labeled_oos_paths_extracted": False,
        "runtime_snapshot_json_extracted": False,
        "assets": [],
        "missing_assets": [],
    }
    for name in ASSETS:
        path = ROOT / name
        if not path.exists():
            report["missing_assets"].append(name)
            continue
        report["assets"].append(audit_archive(path))
    (OUT / "release_source_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [
        "# GitHub Release Source-Only Archive Audit",
        "",
        "- Market CSV/Parquet/GZ payloads opened: **NO**",
        "- Binary models/databases opened: **NO**",
        "- 2025+ member payloads opened: **NO** (all year-tagged OOS paths quarantined)",
        "- Non-contract JSON runtime snapshots/readings: **SKIPPED**",
        "",
        "## Assets",
    ]
    for asset in report["assets"]:
        extracted = asset["extracted"]
        lines += [
            f"### {asset['archive']}",
            f"- SHA-256: `{asset['sha256']}`",
            f"- ZIP members inventoried: {len(asset['members'])}",
            f"- Source/document files extracted: {len(extracted)}",
        ]
        lines += [f"  - `{p}`" for p in extracted]
    if report["missing_assets"]:
        lines += ["", "## Missing assets"] + [f"- {x}" for x in report["missing_assets"]]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "assets_found": len(report["assets"]),
        "assets_missing": report["missing_assets"],
        "source_files_extracted": sum(len(x["extracted"]) for x in report["assets"]),
        "archives": [{"name": x["archive"], "sha256": x["sha256"], "source_files": len(x["extracted"])} for x in report["assets"]],
    }, indent=2))


if __name__ == "__main__":
    main()
