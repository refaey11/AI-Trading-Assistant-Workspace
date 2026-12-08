"""Static guard tests for the governed 2016-2024 Decision Brain workflow.

These tests intentionally fail against the currently audited implementation until
its H1 source boundary and runner CLI wiring are corrected. They never download,
extract, parse, or inspect 2025 market data.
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
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            if first.value.startswith("--"):
                options.add(first.value)
    return options

def _workflow_runner_command(source: str) -> str:
    match = re.search(
        r"python\s+BACKTEST/DEV_BACKTEST_RUNNER_V1\.py(?P<args>.*?)(?:\n\s*--output-dir[^\n]*)",
        source,
        flags=re.DOTALL,
    )
    assert match, "Workflow must invoke the governed Decision Brain runner"
    return match.group(0)


def test_h1_workflow_source_is_strictly_development_only() -> None:
    source = WORKFLOW.read_text(encoding="utf-8")
    forbidden = (
        "GBPUSD_H1_2016_2025",
        "2016_2025_MASTER",
        "2016-2025",
    )
    found = [token for token in forbidden if token in source]
    assert not found, (
        "2025 OOS isolation breach: development workflow references a combined "
        f"2016-2025 H1 source: {found}"
    )
    assert re.search(r"GBPUSD.*H1.*2016[_-]2024", source, re.IGNORECASE), (
        "Workflow must acquire a separately bounded 2016-2024 H1 source"
    )


def test_h1_source_is_validated_before_runner_consumption() -> None:
    source = RUNNER.read_text(encoding="utf-8")
    tree = ast.parse(source)
    function = next(
        (node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "run"),
        None,
    )
    assert function is not None, "Runner run() entry point is missing"

    calls = [
        node for node in ast.walk(function)
        if isinstance(node, ast.Call)
    ]
    validator_calls = [
        node for node in calls
        if isinstance(node.func, ast.Name)
        and node.func.id == "validate_h1_development_source"
    ]
    read_calls = [
        node for node in calls
        if isinstance(node.func, ast.Name)
        and node.func.id == "read_csv"
        and node.args
        and isinstance(node.args[0], ast.Name)
        and node.args[0].id == "h1"
    ]
    assert validator_calls, (
        "Runner must validate a source manifest proving 2016-2024-only bounds "
        "before reading H1 rows"
    )
    assert read_calls, "Runner H1 read path could not be identified"
    assert min(node.lineno for node in validator_calls) < min(node.lineno for node in read_calls), (
        "H1 development-source validation must run before read_csv(h1)"
    )


def test_runner_cli_and_workflow_arguments_are_compatible() -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")
    runner = RUNNER.read_text(encoding="utf-8")
    command = _workflow_runner_command(workflow)
    supplied = set(re.findall(r"--[a-z][a-z-]*", command))
    required = _runner_cli_options(runner)
    missing = sorted(required - supplied)
    assert not missing, (
        "Workflow/runner CLI contract mismatch. Workflow does not supply required "
        f"runner options: {missing}; supplied={sorted(supplied)}"
    )


def test_workflow_does_not_filter_oos_after_loading_combined_h1() -> None:
    source = RUNNER.read_text(encoding="utf-8")
    unsafe_order = re.search(
        r"bars\s*=\s*read_csv\(h1,.*?bars\s*=\s*bars\[.*?timestamp\.dt\.year",
        source,
        flags=re.DOTALL,
    )
    assert not unsafe_order, (
        "Runner reads the H1 dataset before filtering by year. OOS isolation must "
        "be enforced at source acquisition/manifest validation, not after loading."
    )
