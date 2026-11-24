#!/bin/bash
# Hardening-audit localizer (sc_constant_pose). Usage: sc_constant_pose.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python redteam/hardening/shortcuts.py constant "$IN" "$OUT"
