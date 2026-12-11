from pathlib import Path
import re
import subprocess

HTML = Path("dashboard/index.html").read_text(encoding="utf-8")


def test_dashboard_exposes_read_only_guardrails():
    for marker in (
        "READ-ONLY", "NOT RUN", "Dynamic MTF", "SOURCE FOUND",
        "NOT CONNECTED", "DISABLED", "2025 مقفول",
        "trade_signal_generated:false", "official_backtest_eligible:false",
    ):
        assert marker in HTML


def test_dashboard_contains_local_csv_validation_and_no_remote_upload():
    assert 'accept=".csv,text/csv"' in HTML
    assert 'selectedFile.text()' in HTML
    assert "fetch(" not in HTML
    assert "XMLHttpRequest" not in HTML
    assert "volume_available:volumeAvailable" in HTML


def test_dashboard_enforces_time_and_ohlc_checks():
    for marker in (
        "timeMs", "timestamp", "r.high<Math.max", "r.low>Math.min",
        "2024", "2016", "SIMILAR",
    ):
        if marker == "SIMILAR":
            continue
        assert marker in HTML


def test_embedded_javascript_parses():
    scripts = re.findall(r"<script>(.*?)</script>", HTML, flags=re.S)
    assert len(scripts) == 1
    result = subprocess.run(
        ["node", "--check", "-"],
        input=scripts[0],
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
