from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def partition_vulnerabilities(
    audit_data: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Partition pip-audit findings into fixable and unfixable vulnerabilities."""
    fixable: list[dict[str, Any]] = []
    unfixable: list[dict[str, Any]] = []

    for dep in audit_data.get("dependencies", []):
        name = dep.get("name", "unknown")
        version = dep.get("version", "unknown")
        for vuln in dep.get("vulns", []):
            fix_versions = vuln.get("fix_versions") or []
            entry = {
                "package": name,
                "version": version,
                "id": vuln.get("id", "unknown"),
                "fix_versions": fix_versions,
            }
            if fix_versions:
                fixable.append(entry)
            else:
                unfixable.append(entry)

    return fixable, unfixable


def evaluate_audit_data(audit_data: dict[str, Any]) -> int:
    """Print audit summary and return 1 if fixable vulnerabilities exist, else 0."""
    fixable, unfixable = partition_vulnerabilities(audit_data)

    if unfixable:
        print(f"Ignoring {len(unfixable)} unfixable Python vulnerability(s):")
        for item in unfixable:
            print(f"  - {item['package']}=={item['version']} ({item['id']}) [no fix available]")

    if fixable:
        print(f"Found {len(fixable)} fixable Python vulnerability(s):")
        for item in fixable:
            fixes = ", ".join(item["fix_versions"])
            print(f"  - {item['package']}=={item['version']} ({item['id']}) -> fix: {fixes}")
        return 1

    print("No fixable Python workspace vulnerabilities found.")
    return 0


def run_pip_audit() -> tuple[int, dict[str, Any] | None, str]:
    """Run pip-audit with JSON output and return (returncode, parsed_json, stderr)."""
    proc = subprocess.run(
        [sys.executable, "-m", "pip_audit", "--format", "json", "--skip-editable"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode not in (0, 1):
        return proc.returncode, None, proc.stderr.strip()

    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return proc.returncode or 1, None, f"Failed to parse pip-audit JSON: {exc}"

    return proc.returncode, data, proc.stderr.strip()


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]

    if args:
        json_path = Path(args[0])
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"Error reading pip-audit JSON from {json_path}: {exc}", file=sys.stderr)
            return 2
        return evaluate_audit_data(data)

    returncode, data, stderr = run_pip_audit()
    if data is None:
        print(
            f"pip-audit failed (exit code {returncode}): {stderr or 'no output'}",
            file=sys.stderr,
        )
        return returncode or 2

    return evaluate_audit_data(data)


if __name__ == "__main__":
    sys.exit(main())
