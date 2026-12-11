import importlib.util
from pathlib import Path
import pandas as pd

SPEC = importlib.util.spec_from_file_location(
    "mtf_archive_audit", Path("tools/audit_mtf_alignment_archive.py")
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_member_allowlist_accepts_only_2016_to_2024():
    for year in range(2016, 2025):
        assert MODULE.allowed_member(f"GBPUSD_M5_MTF_ALIGNMENT_{year}.csv")


def test_member_allowlist_rejects_oos_and_nonannual_files():
    assert not MODULE.allowed_member("GBPUSD_M5_MTF_ALIGNMENT_2025.csv")
    assert not MODULE.allowed_member("GBPUSD_M5_MTF_ALIGNMENT_2026.csv")
    assert not MODULE.allowed_member("FINAL_MANIFEST.csv")
    assert not MODULE.allowed_member("nested/2025/GBPUSD_M5_MTF_ALIGNMENT_2025.csv")


def test_complete_row_mask_excludes_missing_without_imputation():
    frame = pd.DataFrame({
        "mtf_trend_score": [1.0, 0.5, 0.2],
        "M5_trend_regime": [1.0, 1.0, 0.0],
        "M15_trend_regime": [None, 1.0, 0.0],
    })
    mask = MODULE.complete_row_mask(frame, ["mtf_trend_score", "M5_trend_regime", "M15_trend_regime"])
    assert mask.tolist() == [False, True, True]
    assert frame["M15_trend_regime"].isna().sum() == 1


def test_complete_row_mask_fails_closed_when_required_field_is_absent():
    frame = pd.DataFrame({"mtf_trend_score": [1.0]})
    mask = MODULE.complete_row_mask(frame, ["mtf_trend_score", "M15_trend_regime"])
    assert mask.tolist() == [False]
