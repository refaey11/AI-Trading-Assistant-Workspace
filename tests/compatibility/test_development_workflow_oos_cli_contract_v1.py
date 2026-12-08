"""Fail-closed guards for the governed 2016-2024 Decision Brain path.

These tests inspect code and configuration only. They never download, extract,
parse, or inspect protected 2025 market data.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GITHUB_WORKFLOW = ROOT / ".github/workflows/development-decision-brain-backtest-2016-2024.yml"
CIRCLECI_ACQUIRE = ROOT / "BACKTEST/CIRCLECI_ACQUIRE_GOVERNED_SOURCES.py"
CIRCLECI_WRAPPER = ROOT / "BACKTEST/CIRCLECI_RUN_GOVERNED_BACKTEST.py"
CANONICAL_RUNNER = ROOT / "BACKTEST/GOVERNED_CANONICAL_RUNNER_V3.py"
LEGACY_RUNNER = ROOT / "BACKTEST/DEV_BACKTEST_RUNNER_V1.py"


def _runner_cli_options(source: str) -> set[str]:
    tree = ast.parse(source)
    options: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.For) and isinstance(node.target, ast.Name):
            if node.target.id in {"name", "n"} and isinstance(node.iter, ast.Tuple | ast.List):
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


def test_github_workflow_is_manual_preflight_only() -> None:
    source = GITHUB_WORKFLOW.read_text(encoding="utf-8")
    assert "workflow_dispatch:" in source
    assert not re.search(r"(?m)^\s{2}push:\s*$", source)
    assert "PREFLIGHT_ONLY" in source
    assert "2025_OOS_LOCKED" in source
    assert "GBPUSD_H1_2016_2025" not in source
    assert "BACKTEST/DEV_BACKTEST_RUNNER_V1.py" not in source


def test_circleci_source_acquisition_fails_before_any_download() -> None:
    source = CIRCLECI_ACQUIRE.read_text(encoding="utf-8")
    main_start = source.index("def main()")
    guard = source.index("BLOCKED_2025_OOS_SOURCE_MANIFEST")
    download_loop = source.index("for name, remote_path in FILES.items()")
    assert main_start < guard < download_loop
    assert "No Dropbox source was downloaded or extracted." in source


def test_canonical_runner_cli_matches_circleci_wrapper() -> None:
    runner = CANONICAL_RUNNER.read_text(encoding="utf-8")
    wrapper = CIRCLECI_WRAPPER.read_text(encoding="utf-8")
    required = {
        "--h1", "--market", "--mtf", "--murphy", "--nison",
        "--historical-context", "--historical-outcome",
        "--similarity", "--retrieval", "--output-dir",
    }
    options = _runner_cli_options(runner)
    supplied = set(re.findall(r'"(--[a-z0-9][a-z0-9-]*)"', wrapper))
    assert required.issubset(options), f"Canonical runner CLI missing: {sorted(required - options)}"
    assert required.issubset(supplied), f"CircleCI wrapper missing: {sorted(required - supplied)}"
    assert "--context" not in supplied


def test_canonical_runner_is_only_safe_with_development_only_source_bundle() -> None:
    source = CANONICAL_RUNNER.read_text(encoding="utf-8").replace(" ", "")
    assert "bars=read_csv(args.h1" in source
    assert "bars=bars[(bars.timestamp.dt.year>=2016)&(bars.timestamp.dt.year<=2024)]" in source
    # Since the runner reads the supplied H1 file before filtering, acquisition must
    # remain blocked until every source in the bundle is independently 2016-2024-only.
    acquisition = CIRCLECI_ACQUIRE.read_text(encoding="utf-8")
    assert "BLOCKED_2025_OOS_SOURCE_MANIFEST" in acquisition


def test_legacy_runner_is_not_used_as_the_official_execution_path() -> None:
    legacy = LEGACY_RUNNER.read_text(encoding="utf-8")
    github_workflow = GITHUB_WORKFLOW.read_text(encoding="utf-8")
    assert '"DIAGNOSTIC_NOT_OFFICIAL"' in legacy
    assert '"costs_applied":False' in legacy
    assert '"official_claim_allowed":False' in legacy
    assert "BACKTEST/DEV_BACKTEST_RUNNER_V1.py" not in github_workflow
