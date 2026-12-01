#!/usr/bin/env bash
# Ставит зависимости для tools/bp_assets.py.
# Windows: python -m pip install -r requirements.txt
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m pip install -r requirements.txt || python3 -m pip install --break-system-packages -r requirements.txt
python3 tests/test_bp_assets.py
