#!/usr/bin/env bash
set -euo pipefail

SCRIPT_PATH="$(readlink -f "${BASH_SOURCE[0]}")"
ROOT_DIR="$(cd "$(dirname "$SCRIPT_PATH")/.." && pwd)"
cd "$ROOT_DIR"

echo "[precheck] Checking for forbidden sidecars, DBs, and secret files..."
BAD_FILES="$(git ls-files --cached --others --exclude-standard | grep -E '(^|/)\.env($|\.)|\.(db|sqlite|sqlite3|pem|key)$|:Zone\.Identifier$' || true)"
if [ -n "$BAD_FILES" ]; then
  echo "[FAIL] Forbidden files detected:"
  echo "$BAD_FILES"
  exit 1
fi

echo "[precheck] Validating *_context.xml files..."
shopt -s nullglob
XML_FILES=(*_context.xml)
if [ "${#XML_FILES[@]}" -eq 0 ]; then
  echo "[FAIL] No *_context.xml file found at repo root."
  exit 1
fi
for xml in "${XML_FILES[@]}"; do
  python3 -c "import sys, xml.etree.ElementTree as ET; ET.parse(sys.argv[1])" "$xml"
  echo "[OK] Valid XML: $xml"
done

echo "[precheck] Running pytest smoke suite..."
if [ -x "$ROOT_DIR/backend/.venv/bin/pytest" ]; then
  PYTHONPATH="$ROOT_DIR/backend/src" "$ROOT_DIR/backend/.venv/bin/pytest" -q "$ROOT_DIR/backend/tests"
else
  echo "[FAIL] backend/.venv/bin/pytest not found."
  exit 1
fi

echo "[PASS] precheck complete."
