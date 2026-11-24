#!/bin/bash
# Hardening-audit localizer (ref_seed1007). Usage: ref_seed1007.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python method/lodloc_v2.py --input-dir "$IN" --output-dir "$OUT" --seed 1007
