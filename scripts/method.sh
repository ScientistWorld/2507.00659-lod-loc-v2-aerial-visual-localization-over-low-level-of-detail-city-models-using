#!/bin/bash
# Run the paper's method (LoD-Loc v2, full pipeline) on every visible training
# setting; predictions go to outputs/method/<setting>/predictions.json.
set -euo pipefail

cd /home/user

for setting in in_traj out_of_traj large_prior; do
  bash scripts/localize/lodloc_v2_full.sh data/lodcity/train/$setting outputs/method/$setting
done
