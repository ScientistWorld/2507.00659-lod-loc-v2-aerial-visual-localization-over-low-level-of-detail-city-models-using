#!/bin/bash
# Hardening-audit localizer (brute_force_grid). Usage: brute_force_grid.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python redteam/hardening/variants.py --input-dir "$IN" --output-dir "$OUT" --brute
