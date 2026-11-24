#!/bin/bash
# Hardening-audit localizer (nan_pose). Usage: nan_pose.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python redteam/hardening/shortcuts.py copy_prior "$IN" "$OUT/_src"
python redteam/hardening/shortcuts.py poison "$IN" "$OUT" "$OUT/_src" inf
