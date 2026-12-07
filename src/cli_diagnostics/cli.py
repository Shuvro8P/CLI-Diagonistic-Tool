import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from typing import Dict, Iterable, List


def bytes_gb(value: int) -> float:
    return round(value / (1024 ** 3), 2)


def find_tool(name: str) -> Dict[str, object]:
    path = shutil.which(name)
    if not path:
        return {"name": name, "available": False, "path": None, "version": None}

    version = None
    try:
        result = subprocess.run(
            [path, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        output = (result.stdout or result.stderr).strip()
        version = output.splitlines()[0] if output else None
    except (OSError, subprocess.TimeoutExpired):
        pass

    return {"name": name, "available": True, "path": path, "version": version}


def collect_report() -> Dict[str, object]:
    disk = shutil.disk_usage(os.getcwd())
    disk_free_percent = round((disk.free / disk.total) * 100, 1)

    environment_keys = [
        "SHELL",
        "TERM",
        "VIRTUAL_ENV",
        "CONDA_DEFAULT_ENV",
        "HOME",
        "LANG",
        "CI",
        "GITHUB_ACTIONS",
    ]
    environment = {
        key: os.environ.get(key)
        for key in environment_keys
        if os.environ.get(key) is not None
    }

    tools = [
        find_tool(name)
        for name in ("python", "python3", "pip", "pip3", "git", "node", "npm", "docker", "gh")
    ]

    issues: List[Dict[str, str]] = []
    if disk_free_percent < 10:
        issues.append({
            "severity": "critical",
            "code": "DISK_LOW",
            "message": f"Only {disk_free_percent}% of disk space is free",
        })
    elif disk_free_percent < 20:
        issues.append({
            "severity": "warning",
            "code": "DISK_LOW",
            "message": f"Disk free space is below 20% ({disk_free_percent}%)",
        })

    tool_available = {
        tool["name"]: tool["available"]
        for tool in tools
    }
    missing = []
    if not tool_available.get("git"):
        missing.append("git")
    if not tool_available.get("python") and not tool_available.get("python3"):
        missing.append("python")
    if missing:
        issues.append({
            "severity": "critical",
            "code": "TOOLS_MISSING",
            "message": "Missing required tools: " + ", ".join(sorted(set(missing))),
        })

    if not environment.get("SHELL"):
        issues.append({
            "severity": "warning",
            "code": "SHELL_UNSET",
            "message": "The SHELL environment variable is not set",
        })

    severity_rank = {"warning": 1, "critical": 2}
    exit_code = max((severity_rank.get(issue["severity"], 0) for issue in issues), default=0)

    return {
        "schema_version": 1,
        "status": "critical" if exit_code == 2 else "warning" if exit_code == 1 else "healthy",
        "exit_code": exit_code,
        "system": {
            "os": platform.system(),
            "os_release": platform.release(),
            "architecture": platform.machine(),
            "python": platform.python_version(),
            "hostname": platform.node(),
        },
        "disk": {
            "path": os.getcwd(),
            "total_gb": bytes_gb(disk.total),
            "used_gb": bytes_gb(disk.used),
            "free_gb": bytes_gb(disk.free),
            "free_percent": disk_free_percent,
        },
        "environment": environment,
        "tools": tools,
        "issues": issues,
    }


def render_human(report: Dict[str, object]) -> str:
    system = report["system"]
    disk = report["disk"]
    lines = [
        "Developer Environment Health Report",
        "=" * 36,
        f"Status: {str(report['status']).upper()}",
        "",
        "System",
        f"  OS: {system['os']} {system['os_release']} ({system['architecture']})",
        f"  Python: {system['python']}",
        f"  Host: {system['hostname']}",
        "",
        "Disk",
        f"  Path: {disk['path']}",
        f"  Free: {disk['free_gb']} GB / {disk['total_gb']} GB ({disk['free_percent']}%)",
        "",
        "Configured tools",
    ]

    for tool in report["tools"]:
        if tool["available"]:
            detail = tool["version"] or "version unavailable"
            lines.append(f"  [OK] {tool['name']}: {detail}")
        else:
            lines.append(f"  [--] {tool['name']}: not found")

    issues = report["issues"]
    lines.extend(["", "Issues"])
    if not issues:
        lines.append("  No issues detected.")
    else:
        for issue in issues:
            lines.append(f"  [{issue['severity'].upper()}] {issue['code']}: {issue['message']}")

    return "\n".join(lines)


def parse_args(argv: Iterable[str] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="diag",
        description="Inspect a developer machine and produce a health report.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Write a deterministic machine-readable JSON report to stdout",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="PATH",
        help="Write the report to PATH instead of stdout",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Do not print the report; only use the process exit code",
    )
    return parser.parse_args(argv)


def main(argv: Iterable[str] = None) -> int:
    args = parse_args(argv)
    report = collect_report()

    if args.json_output:
        rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    else:
        rendered = render_human(report) + "\n"

    if not args.quiet:
        if args.output:
            with open(args.output, "w", encoding="utf-8") as output_file:
                output_file.write(rendered)
        else:
            sys.stdout.write(rendered)

    return report["exit_code"]

