#!/bin/bash
# Localizer entry point (interface shared by every method scored in this gym).
#
# Usage: scripts/localize/lodloc_v2_no_select.sh <input_setting_dir> <output_dir>
#   <input_setting_dir> holds setting.json, queries.json, scenes/ and masks/
#   (see briefing/evaluation.md). The script must write
#   <output_dir>/predictions.json with one 4-DoF pose per query id.
#
# The evaluators run every scripts/localize/*.sh on every benchmark setting;
# the file name (without .sh) is the method name in the score files.
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../.."
exec python method/lodloc_v2.py --input-dir "$IN" --output-dir "$OUT" --variant no_select --seed 7
