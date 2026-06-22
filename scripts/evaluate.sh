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

if [ -f outputs/prior/predictions.json ]; then
  runs+=(--run uavd4l_lodv2_low_lod prior outputs/prior/predictions.json)
fi
if [ -f outputs/prior_large/predictions.json ]; then
  runs+=(--run convergence_large_prior_error prior outputs/prior_large/predictions.json)
fi
if [ -f outputs/lodloc_v2_full/predictions.json ]; then
  runs+=(--run uavd4l_lodv2_low_lod lodloc_v2_full outputs/lodloc_v2_full/predictions.json)
  runs+=(--run component_ablation lodloc_v2_full outputs/lodloc_v2_full/predictions.json)
fi
if [ -f outputs/lodloc_v2_large_prior/predictions.json ]; then
  runs+=(--run convergence_large_prior_error lodloc_v2_full outputs/lodloc_v2_large_prior/predictions.json)
fi
if [ -f outputs/lodloc_v2_no_refine/predictions.json ]; then
  runs+=(--run component_ablation lodloc_v2_no_refine outputs/lodloc_v2_no_refine/predictions.json)
fi
if [ -f outputs/lodloc_v2_no_select/predictions.json ]; then
  runs+=(--run component_ablation lodloc_v2_no_select outputs/lodloc_v2_no_select/predictions.json)
fi

if [ "${#runs[@]}" -eq 0 ]; then
  echo "No prediction files found under outputs/." >&2
  exit 1
fi

python eval/evaluate_lod.py \
  --queries data/synthetic_lod/queries.json \
  --data-root data/synthetic_lod \
  --output scoring/scores.json \
  "${runs[@]}"

python validate.py --compare
