import json

from cli_diagnostics.cli import collect_report, main, render_human


def test_report_has_required_sections():
    report = collect_report()
    assert report["schema_version"] == 1
    assert {"system", "disk", "environment", "tools", "issues"} <= report.keys()
    assert 0 <= report["exit_code"] <= 2


def test_human_report_contains_status_and_disk():
    report = collect_report()
    rendered = render_human(report)
    assert "Developer Environment Health Report" in rendered
    assert "Status:" in rendered
    assert "Disk" in rendered


def test_main_json_output(capsys):
    assert main(["--json"]) in (0, 1, 2)
    output = capsys.readouterr().out
    report = json.loads(output)
    assert report["status"] in {"healthy", "warning", "critical"}
