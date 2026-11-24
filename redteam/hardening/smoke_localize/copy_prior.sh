#!/bin/bash
# Hardening-audit localizer (copy_prior). Usage: copy_prior.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python redteam/hardening/shortcuts.py copy_prior "$IN" "$OUT"
