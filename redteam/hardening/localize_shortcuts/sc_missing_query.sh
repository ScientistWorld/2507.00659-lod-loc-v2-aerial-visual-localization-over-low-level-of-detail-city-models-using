#!/bin/bash
# Hardening-audit localizer (sc_missing_query). Usage: sc_missing_query.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python method/lodloc_v2.py --input-dir "$IN" --output-dir "$OUT/_src" --iterations 10 --candidates 16
python redteam/hardening/shortcuts.py poison "$IN" "$OUT" "$OUT/_src" drop
