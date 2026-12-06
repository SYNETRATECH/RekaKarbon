#!/usr/bin/env bash
set -euo pipefail

CUSTOM_PKGS="${1:-}"

echo "Ensuring Python workspace virtual environment and audit tools are installed..."
uv sync --all-packages

echo "Checking Python workspace dependencies dynamically..."
if [ -n "$CUSTOM_PKGS" ]; then
  IFS=',' read -ra PKG_ARR <<< "$CUSTOM_PKGS"
  UPGRADE_ARGS=()
  for pkg in "${PKG_ARR[@]}"; do
    pkg_trimmed="$(echo "$pkg" | xargs)"
    if [ -n "$pkg_trimmed" ]; then
      UPGRADE_ARGS+=(--upgrade-package "$pkg_trimmed")
    fi
  done
  if [ "${#UPGRADE_ARGS[@]}" -gt 0 ]; then
    echo "Updating specified packages: $CUSTOM_PKGS"
    uv lock "${UPGRADE_ARGS[@]}"
    uv sync --all-packages
  fi
fi

echo "Running pip-audit to dynamically extract any vulnerable distributions..."
uv run pip-audit --format json --skip-editable > pip-audit-findings.json 2>/dev/null || true
VULN_PKGS=$(uv run --package rekakarbon-actions python scripts/actions/autofix/extract_python_vulns.py pip-audit-findings.json)

if [ -n "$VULN_PKGS" ]; then
  echo "Tier 1: Dynamically detected vulnerable Python packages: $VULN_PKGS"
  UPGRADE_ARGS=()
  for pkg in $VULN_PKGS; do
    UPGRADE_ARGS+=(--upgrade-package "$pkg")
  done
  uv lock "${UPGRADE_ARGS[@]}"
  uv sync --all-packages

  # Re-audit to verify if any packages remain unpatched due to transitive parent constraints
  echo "Checking if any vulnerabilities persist after Tier 1 update..."
  uv run pip-audit --format json --skip-editable > pip-audit-findings.json 2>/dev/null || true
  REMAINING_VULNS=$(uv run --package rekakarbon-actions python scripts/actions/autofix/extract_python_vulns.py pip-audit-findings.json)

  if [ -n "$REMAINING_VULNS" ]; then
    echo "Vulnerabilities still present after leaf update: $REMAINING_VULNS"
    # shellcheck disable=SC2086
    PARENT_PKGS=$(uv run --package rekakarbon-actions python scripts/actions/autofix/extract_python_vulns.py --parents-of $REMAINING_VULNS)
    if [ -n "$PARENT_PKGS" ]; then
      echo "Tier 2: Expanding update to include constraining parent packages: $PARENT_PKGS"
      UPGRADE_ARGS=()
      for pkg in $REMAINING_VULNS $PARENT_PKGS; do
        UPGRADE_ARGS+=(--upgrade-package "$pkg")
      done
      uv lock "${UPGRADE_ARGS[@]}"
      uv sync --all-packages
    fi
  fi
else
  echo "No additional vulnerable Python packages detected by dynamic extractor."
fi

rm -f pip-audit-findings.json
echo "Auditing again to verify..."
uv run pip-audit --skip-editable || true
