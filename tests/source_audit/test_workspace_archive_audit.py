import importlib.util
from pathlib import Path
from zipfile import ZipFile

SPEC = importlib.util.spec_from_file_location(
    "workspace_audit", Path("tools/audit_gbpusd_workspace_archive.py")
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_workspace_audit_extracts_only_source_and_contract_documents():
    assert MODULE.should_extract("src/adapter.py", 500, 0o100644) == (True, "EXTRACT_SOURCE_OR_DOCUMENT")
    assert MODULE.should_extract("contracts/DYNAMIC_MTF_BINDING_CONTRACT_V1.json", 500, 0o100644) == (True, "EXTRACT_CONTRACT_OR_SPEC")
    assert MODULE.should_extract("readings/LATEST_MARKET_READINGS.json", 500, 0o100644) == (False, "SKIP_NON_SOURCE_OR_DATA_MEMBER")


def test_workspace_audit_never_opens_market_data_or_oos_members():
    assert MODULE.should_extract("data/M5.csv", 1000, 0o100644) == (False, "SKIP_MARKET_DATA_OR_BINARY")
    assert MODULE.should_extract("2025/OOS_SOURCE.py", 1000, 0o100644) == (False, "SKIP_UNSAFE_OR_OOS_PATH")
    assert MODULE.should_extract("data/oversized.py", MODULE.MAX_MEMBER_BYTES + 1, 0o100644) == (False, "SKIP_OVERSIZE_MEMBER")


def test_volume_allowlist_is_limited_to_six_2020_2024_files():
    assert len(MODULE.VOLUME_FILES) == 6
    assert all("_2020_2024.csv" in path for path in MODULE.VOLUME_FILES)
    assert {Path(path).name.split("_")[1] for path in MODULE.VOLUME_FILES} == {"M5", "M15", "M30", "H1", "H4", "D1"}


def test_volume_csv_qa_checks_only_explicit_2020_2024_rows(tmp_path):
    archive_path = tmp_path / "volume-fixture.zip"
    member = MODULE.VOLUME_FILES[0]
    with ZipFile(archive_path, "w") as archive:
        archive.writestr(
            member,
            "bar_close_timestamp,volume,previous_volume,volume_direction,volume_change_available,volume_ratio_to_previous,m1_count,source_timeframe\n"
            "2020-01-02T00:05:00+00:00,10,9,UP,TRUE,1.11,5,M1_TitanFX_2020_2024\n"
            "2024-12-31T23:55:00+00:00,12,10,DOWN,TRUE,1.20,5,M1_TitanFX_2020_2024\n",
        )
    with ZipFile(archive_path) as archive:
        result = MODULE.audit_volume_csv(archive, member)
    assert result["status"] == "PASS"
    assert result["rows"] == 2
    assert result["positive_volume_rows"] == 2
    assert result["out_of_window_timestamps"] == 0
    assert result["duplicate_timestamps"] == 0
