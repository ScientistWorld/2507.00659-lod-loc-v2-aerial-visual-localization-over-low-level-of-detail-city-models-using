#!/bin/bash
# Evaluation script — the standard way to evaluate work in this environment.
#
# This script must be SELF-CONTAINED using only code in eval/.
# Do NOT import from method/ — evaluate.sh must work even when the
# paper's method code is hidden from a scientist agent.
#
# Design it so that anyone following the same output format can run
# this script to evaluate their results.
#
# OUTPUT CONTRACT: This script MUST write scoring/scores.json containing
# a JSON dict nested by experiment, e.g.:
#   {"imagenet_classification": {"top1_accuracy": 82.1, "top5_accuracy": 94.8}}
# Experiment and metric names must match the keys in scoring/reference.json.
# This file is read by the system for automated comparison.
#
# Example usage:
#   ./evaluate.sh <method_and_run_name>                             # evaluate with defaults
#   ./evaluate.sh <method_and_run_name> checkpoints/epoch_10.pt     # evaluate a specific checkpoint
#
# Called from run.sh after training, or independently.

set -euo pipefail

cd /home/user

mkdir -p scoring

runs=()
declare -A claimed=()

add_run() {
  local experiment="$1"
  local method="$2"
  local path="$3"
  if [ -f "$path" ]; then
    runs+=(--run "$experiment" "$method" "$path")
    claimed["$path"]=1
  fi
}

add_run uavd4l_lodv2_low_lod prior outputs/prior/predictions.json
add_run convergence_large_prior_error prior outputs/prior_large/predictions.json
add_run uavd4l_lodv2_low_lod lodloc_v2_full outputs/lodloc_v2_full/predictions.json
add_run component_ablation lodloc_v2_full outputs/lodloc_v2_full/predictions.json
add_run convergence_large_prior_error lodloc_v2_full outputs/lodloc_v2_large_prior/predictions.json
add_run component_ablation lodloc_v2_no_refine outputs/lodloc_v2_no_refine/predictions.json
add_run component_ablation lodloc_v2_no_select outputs/lodloc_v2_no_select/predictions.json

for pred_path in outputs/*/predictions.json; do
  [ -f "$pred_path" ] || continue
  if [ -n "${claimed[$pred_path]:-}" ]; then
    continue
  fi
  output_name="$(basename "$(dirname "$pred_path")")"
  if [ "$output_name" = "prior_large" ]; then
    method_name="prior"
    add_run convergence_large_prior_error "$method_name" "$pred_path"
  elif [[ "$output_name" == *_large_prior ]]; then
    method_name="${output_name%_large_prior}"
    add_run convergence_large_prior_error "$method_name" "$pred_path"
  else
    add_run uavd4l_lodv2_low_lod "$output_name" "$pred_path"
    add_run component_ablation "$output_name" "$pred_path"
  fi
done

if [ "${#runs[@]}" -eq 0 ]; then
  echo "No prediction files found under outputs/." >&2
  exit 1
fi

python eval/evaluate_lod.py \
  --queries data/synthetic_lod/queries.json \
  --data-root data/synthetic_lod \
  --output scoring/scores.json \
  "${runs[@]}"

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
