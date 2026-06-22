#!/bin/bash
# Evaluate held-out test-slice scores for the same methods scored on train.
#
# If scoring/scores_train.json exists, this script uses it to replay the exact
# experiment/method set on eval/test/. Otherwise it falls back to disk discovery
# so the script remains callable standalone.

set -euo pipefail

cd /home/user

mkdir -p scoring

python eval/test/evaluate.py \
  --queries data/synthetic_lod/queries.json \
  --data-root data/synthetic_lod \
  --outputs-root outputs \
  --train-scores scoring/scores_train.json \
  --output scoring/scores_test.json
