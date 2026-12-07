# CLI Diagnostics Tool

An installable Python command-line tool that inspects a developer machine and produces a deterministic environment health report.

## Install

Use an isolated virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install .
```

## Usage

```bash
diag
diag --json
diag --json --output report.json
diag --quiet
```

The report includes operating system details, Python version, disk usage, selected environment variables, and availability of common developer tools.

Environment variable values are limited to a fixed allowlist and never include credentials or secret-bearing values.

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | Healthy |
| 1 | Warning |
| 2 | Critical |

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[test]"
pytest
```
