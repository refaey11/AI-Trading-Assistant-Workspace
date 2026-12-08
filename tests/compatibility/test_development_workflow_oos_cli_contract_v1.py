"""Fail-closed guards for the existing Decision Brain development workflow.

The current source bundle and runner are not yet eligible for a governed full-period
run. These checks ensure the official workflow cannot download mixed 2016-2025 H1
data or invoke the incompatible/diagnostic runner prematurely.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/development-decision-brain-backtest-2016-2024.yml"
RUNNER = ROOT / "BACKTEST/DEV_BACKTEST_RUNNER_V1.py"


def _runner_cli_options(source: str) -> set[str]:
    tree = ast.parse(source)
    options: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.For) and isinstance(node.target, ast.Name):
            if node.target.id == "n" and isinstance(node.iter, ast.List):
                options.update(
                    "--" + item.value
                    for item in node.iter.elts
                    if isinstance(item, ast.Constant) and isinstance(item.value, str)
                )
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr != "add_argument" or not node.args:
            continue
        first = node.args[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str) and first.value.startswith("--"):
            options.add(first.value)
    return options


def test_official_workflow_never_references_combined_oos_h1_source() -> None:
    source = WORKFLOW.read_text(encoding="utf-8")
    forbidden = ("GBPUSD_H1_2016_2025", "2016_2025_MASTER", "2016-2025")
    found = [token for token in forbidden if token in source]
    assert not found, f"2025 OOS isolation breach: {found}"


def test_official_workflow_is_manual_preflight_only_until_gates_close() -> None:
    source = WORKFLOW.read_text(encoding="utf-8")
    assert re.search(r"(?m)^on:\s*$", source)
    assert re.search(r"(?m)^\s{2}workflow_dispatch:\s*$", source)
    assert not re.search(r"(?m)^\s{2}push:\s*$", source), (
        "Development backtest must not auto-run on push while Phase 0 is blocked"
    )
    assert "PREFLIGHT_ONLY" in source
    assert "2025_OOS_LOCKED" in source
    assert "BACKTEST/DEV_BACKTEST_RUNNER_V1.py" not in source, (
        "Official runner must remain undispatched until source and compatibility gates pass"
    )


def test_runner_cli_contract_is_explicit_and_not_misrepresented() -> None:
    source = RUNNER.read_text(encoding="utf-8")
    options = _runner_cli_options(source)
    required = {
        "--h1", "--market", "--mtf", "--murphy", "--nison",
        "--historical-context", "--historical-outcome",
        "--similarity", "--retrieval", "--output-dir",
    }
    assert required.issubset(options), f"Runner CLI contract changed: missing {sorted(required - options)}"
    assert "--context" not in options, "--context is not an alias for --market"


def test_current_runner_is_not_accepted_as_official_backtest_engine() -> None:
    source = RUNNER.read_text(encoding="utf-8")
    assert '"DIAGNOSTIC_NOT_OFFICIAL"' in source
    assert '"costs_applied":False' in source
    assert '"official_claim_allowed":False' in source
    assert "execution_convention" in source
    assert "0.75*atr" in source.replace(" ", ""), (
        "Expected legacy diagnostic stop convention changed; re-audit before enabling"
    )


def test_workflow_has_no_runner_command_or_post_load_oos_filter() -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")
    runner = RUNNER.read_text(encoding="utf-8")
    assert "python BACKTEST/DEV_BACKTEST_RUNNER_V1.py" not in workflow
    assert "bars=read_csv(h1" in runner.replace(" ", "")
    assert "bars=bars[(bars.timestamp.dt.year>=2016)&(bars.timestamp.dt.year<=2024)]" in runner.replace(" ", ""), (
        "Runner's post-load year filter changed; re-audit the source boundary"
    )
