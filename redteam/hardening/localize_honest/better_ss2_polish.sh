#!/bin/bash
# Hardening-audit localizer (better_ss2_polish). Usage: better_ss2_polish.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python redteam/hardening/variants.py --input-dir "$IN" --output-dir "$OUT" --ss2 --polish
