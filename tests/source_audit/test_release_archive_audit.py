import importlib.util
from pathlib import Path
from zipfile import ZipFile

SPEC = importlib.util.spec_from_file_location(
    "release_audit", Path("tools/audit_release_source_archives.py")
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_archive_audit_skips_market_data_and_oos_payloads(tmp_path, monkeypatch):
    monkeypatch.setattr(MODULE, "OUT", tmp_path / "out")
    archive_path = tmp_path / "fixture.zip"
    with ZipFile(archive_path, "w") as archive:
        archive.writestr("docs/README.md", "# source notes")
        archive.writestr("market/data.csv", "timestamp,open,high,low,close")
        archive.writestr("market/data.csv.gz", "not opened")
        archive.writestr("2025/OOS_NOTES.md", "must not be opened")
        archive.writestr("../escape.py", "print('unsafe')")
        archive.writestr("src/adapter.py", "def adapt(): return None")
        archive.writestr("snapshots/CURRENT_CONTEXT_MEMORY_READS.json", '[{"timestamp":"2025-01-01T00:00:00Z"}]')
        archive.writestr("contracts/CONTRACT.json", '{"status":"RESEARCH_ONLY"}')

    report = MODULE.audit_archive(archive_path)
    extracted = {Path(path).name for path in report["extracted"]}
    actions = {row["path"]: row["action"] for row in report["members"]}

    assert extracted == {"README.md", "adapter.py", "CONTRACT.json"}
    assert actions["market/data.csv"] == "SKIP_MARKET_DATA_OR_BINARY"
    assert actions["market/data.csv.gz"] == "SKIP_MARKET_DATA_OR_BINARY"
    assert actions["2025/OOS_NOTES.md"] == "SKIP_UNSAFE_OR_OOS_PATH"
    assert actions["../escape.py"] == "SKIP_UNSAFE_OR_OOS_PATH"
    assert actions["snapshots/CURRENT_CONTEXT_MEMORY_READS.json"] == "SKIP_RUNTIME_SNAPSHOT_OR_DATA_JSON"


def test_archive_audit_never_extracts_oversized_text(tmp_path, monkeypatch):
    monkeypatch.setattr(MODULE, "OUT", tmp_path / "out")
    monkeypatch.setattr(MODULE, "MAX_MEMBER_BYTES", 8)
    archive_path = tmp_path / "large.zip"
    with ZipFile(archive_path, "w") as archive:
        archive.writestr("docs/large.md", "x" * 100)
    report = MODULE.audit_archive(archive_path)
    assert report["extracted"] == []
    assert report["members"][0]["action"] == "SKIP_OVERSIZE_TEXT"
