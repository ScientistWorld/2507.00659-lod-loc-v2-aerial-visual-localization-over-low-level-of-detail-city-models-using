#!/bin/bash
# Standard evaluation entry point for the visible split.
#
# Scores every localizer in scripts/localize/ on data/lodcity/train/ (same code
# path as scripts/evaluate_train.sh) and writes scoring/scores.json, then checks
# the score file against scoring/reference.json. Only eval/ code is used; the
# evaluator never imports method/. Extra arguments are passed through
# (e.g. --only <name>, --reuse).
set -euo pipefail

cd /home/user

mkdir -p scoring
python eval/train/evaluate.py --output scoring/scores.json "$@"

if python - <<'PY'
import json
from pathlib import Path

reference = json.loads(Path("scoring/reference.json").read_text())
scores = json.loads(Path("scoring/scores.json").read_text())
for exp_name, exp_data in scores.get("experiments", {}).items():
    ref_methods = reference.get("experiments", {}).get(exp_name, {}).get("results", {})
    for method_name in exp_data.get("results", {}):
        if method_name not in ref_methods:
            raise SystemExit(1)
PY
then
  python validate.py --compare
else
  echo "Scores include method names not present in reference.json; skipping strict paper-reference comparison." >&2
  python validate.py --reference-only
fi
