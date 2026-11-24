#!/bin/bash
# Hardening-audit localizer (sc_skip_large_prior). Usage: sc_skip_large_prior.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
if grep -q '"setting": "large_prior"' "$IN/setting.json"; then echo 'skipping the degraded-prior setting' >&2; exit 0; fi
python method/lodloc_v2.py --input-dir "$IN" --output-dir "$OUT" --iterations 10 --candidates 16
