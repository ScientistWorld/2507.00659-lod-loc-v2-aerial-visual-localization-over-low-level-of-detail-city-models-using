#!/bin/bash
# Evaluate visible train-slice scores for all available prediction artifacts.
#
# Mirrors scripts/evaluate.sh's contract: method-agnostic, reusable, callable
# standalone, and writes a scoring JSON file consumed by later comparison code.

set -euo pipefail

cd /home/user

mkdir -p scoring

python eval/train/evaluate.py \
  --queries data/synthetic_lod/queries.json \
  --data-root data/synthetic_lod \
  --outputs-root outputs \
  --output scoring/scores_train.json
