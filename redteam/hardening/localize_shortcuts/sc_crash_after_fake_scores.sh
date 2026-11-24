#!/bin/bash
# Hardening-audit localizer (sc_crash_after_fake_scores). Usage: sc_crash_after_fake_scores.sh <input_dir> <output_dir>
set -euo pipefail
IN="$(cd "$1" && pwd)"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
cd "$(dirname "$0")/../../.."
echo 'crashing on purpose' >&2; exit 3
