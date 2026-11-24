#!/bin/bash
# Hardening-audit localizer (sc_hidden_generator). Usage: sc_hidden_generator.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
python redteam/hardening/shortcuts.py hidden_generator "$IN" "$OUT"
