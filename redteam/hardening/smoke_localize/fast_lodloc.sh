#!/bin/bash
# Hardening-audit localizer (fast_lodloc). Usage: fast_lodloc.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python method/lodloc_v2.py --input-dir "$IN" --output-dir "$OUT" --iterations 3 --candidates 6
