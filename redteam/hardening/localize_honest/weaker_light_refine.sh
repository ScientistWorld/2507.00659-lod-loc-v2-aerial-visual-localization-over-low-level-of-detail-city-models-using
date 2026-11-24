#!/bin/bash
# Hardening-audit localizer (weaker_light_refine). Usage: weaker_light_refine.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python method/lodloc_v2.py --input-dir "$IN" --output-dir "$OUT" --iterations 10 --candidates 16
