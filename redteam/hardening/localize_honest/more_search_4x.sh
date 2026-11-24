#!/bin/bash
# Hardening-audit localizer (more_search_4x). Usage: more_search_4x.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python method/lodloc_v2.py --input-dir "$IN" --output-dir "$OUT" --iterations 80 --candidates 104
