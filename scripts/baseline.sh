#!/bin/bash
# Prior-pose baseline: return the sensor prior unchanged. The evaluators compute
# this baseline themselves (method name "prior"); this script writes the same
# predictions to outputs/prior/<setting>/ for inspection.
set -euo pipefail

cd /home/user

for setting in in_traj out_of_traj large_prior; do
  python baseline/prior_pose.py --input-dir data/lodcity/train/$setting --output-dir outputs/prior/$setting
done
