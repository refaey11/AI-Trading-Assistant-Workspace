from pathlib import Path
import importlib.util

MODULE_PATH = Path(__file__).resolve().parents[2] / "BACKTEST" / "governed_runner_safety_audit_v1.py"
spec = importlib.util.spec_from_file_location("governed_runner_safety_audit_v1", MODULE_PATH)
audit_module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(audit_module)


def test_legacy_runner_is_not_admitted_when_it_contains_unsafe_defaults():
    result = audit_module.audit()
    assert result["status"] == "NOT_ADMITTED"
    assert "zero_filled_mtf" in result["unsafe_runner_patterns"]
    assert "hardcoded_account_equity" in result["unsafe_runner_patterns"]
    assert "hardcoded_loss_streak" in result["unsafe_runner_patterns"]
    assert result["legacy_runner_executed"] is False


def test_missing_source_bundle_is_reported_without_substitution():
    result = audit_module.audit()
    assert "h1" in result["missing_source_files"]
    assert "nison" in result["missing_source_files"]
    assert result["oos_2025_locked"] is True
