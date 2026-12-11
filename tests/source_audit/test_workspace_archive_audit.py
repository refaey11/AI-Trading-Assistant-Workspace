import importlib.util
from pathlib import Path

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
