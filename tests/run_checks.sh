#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=== LyrasterOS Static & Structural Acceptance Checks ==="
PYTHONDONTWRITEBYTECODE=1 python3 "$SCRIPT_DIR/validate_lyraster.py" --root "$ROOT_DIR" "$@"

echo "=== LyrasterOS Shell & Behavioral Regression Tests ==="
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s "$ROOT_DIR/tests" -p "test_*.py" -v
