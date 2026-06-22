#!/bin/bash
# Reproduce the paper's results end-to-end.
#
# This script runs inside the compute container and should call
# scripts/baseline.sh and scripts/method.sh to run baselines and
# the paper's method, each of which calls scripts/evaluate.sh.
#
# Assumes:
#   - Container is built (environment/container.sif)
#   - Data and models are downloaded (via scripts/download.sh)
#   - Working directory is /home/user
#
# This is the "gold standard" reproduction — 
# You do not need to run this, but keep this in good shape
# so other agents can easily run a full loop of reproduction and get the paper's numbers.

set -euo pipefail

cd /home/user

python data/generate_synthetic_lod.py
python baseline/prior_pose.py \
  --queries data/synthetic_lod/queries.json \
  --output-dir outputs/prior
python baseline/prior_pose.py \
  --queries data/synthetic_lod/queries.json \
  --output-dir outputs/prior_large \
  --prior-field prior_pose_large
bash scripts/method.sh
