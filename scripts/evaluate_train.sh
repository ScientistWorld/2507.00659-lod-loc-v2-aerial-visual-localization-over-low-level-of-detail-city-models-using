#!/bin/bash
# Train-split evaluation on the visible data in data/lodcity/train/.
#
# Runs every localizer scripts/localize/*.sh on every training setting through
# the same interface as the hidden test and writes scoring/scores_train.json.
# Extra arguments are passed through, e.g.
#   bash scripts/evaluate_train.sh --only my_method        (run one localizer)
#   bash scripts/evaluate_train.sh --reuse                 (rescore outputs/train/)
set -euo pipefail

cd /home/user

mkdir -p scoring

python eval/train/evaluate.py --output scoring/scores_train.json "$@"
