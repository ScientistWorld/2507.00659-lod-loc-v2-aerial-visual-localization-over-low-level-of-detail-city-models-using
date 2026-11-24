#!/bin/bash
# Reproduce the gym's reference results end-to-end (CPU only, no downloads).
#
# The paper's method (method/lodloc_v2.py) and its two ablations are registered
# as localizers in scripts/localize/. Evaluation runs them on the visible
# training split and on the hidden test split; the prior baseline is computed
# by the evaluators. The training data in data/lodcity/train/ is committed.
set -euo pipefail

cd /home/user

bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
cp scoring/scores_train.json scoring/scores.json
python validate.py --compare
