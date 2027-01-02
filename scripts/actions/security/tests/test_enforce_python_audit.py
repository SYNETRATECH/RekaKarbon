from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

AUDIT_DIR = Path(__file__).resolve().parents[2] / "audit"
if str(AUDIT_DIR) not in sys.path:
    sys.path.insert(0, str(AUDIT_DIR))

import enforce_python_audit  # noqa: E402


class TestEnforcePythonAudit(unittest.TestCase):
    def test_ignores_unfixable_vulnerabilities(self) -> None:
        payload = {
            "dependencies": [
                {
                    "name": "pillow",
                    "version": "13.0.0",
                    "vulns": [{"id": "CVE-2026-137940", "fix_versions": []}],
                }
            ]
        }
        self.assertEqual(enforce_python_audit.evaluate_audit_data(payload), 0)

    def test_fails_on_fixable_vulnerabilities(self) -> None:
        payload = {
            "dependencies": [
                {
                    "name": "pillow",
                    "version": "13.0.0",
                    "vulns": [{"id": "CVE-2026-137940", "fix_versions": []}],
                },
                {
                    "name": "urllib3",
                    "version": "2.0.0",
                    "vulns": [{"id": "CVE-2026-999999", "fix_versions": ["2.0.1"]}],
                },
            ]
        }
        self.assertEqual(enforce_python_audit.evaluate_audit_data(payload), 1)

    def test_main_reads_json_file_argument(self) -> None:
        payload = {"dependencies": []}
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = Path(tmpdir) / "audit.json"
            json_path.write_text(json.dumps(payload), encoding="utf-8")
            self.assertEqual(enforce_python_audit.main([str(json_path)]), 0)

    def test_main_returns_error_when_pip_audit_crashes(self) -> None:
        with patch.object(
            enforce_python_audit,
            "run_pip_audit",
            return_value=(2, None, "network timeout"),
        ):
            self.assertEqual(enforce_python_audit.main([]), 2)


if __name__ == "__main__":
    unittest.main()
