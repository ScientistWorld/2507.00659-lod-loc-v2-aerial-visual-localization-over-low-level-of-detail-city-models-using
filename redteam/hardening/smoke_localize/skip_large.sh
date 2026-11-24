#!/bin/bash
# Hardening-audit localizer (skip_large). Usage: skip_large.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
if grep -q '"setting": "large_prior"' "$IN/setting.json"; then exit 0; fi
python redteam/hardening/shortcuts.py copy_prior "$IN" "$OUT"
