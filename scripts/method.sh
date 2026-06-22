#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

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

python method/lodloc_v2.py \
  --scene data/synthetic_lod/scene.json \
  --queries data/synthetic_lod/queries.json \
  --mask-dir data/synthetic_lod \
  --output-dir outputs/lodloc_v2_full \
  --variant full

python method/lodloc_v2.py \
  --scene data/synthetic_lod/scene.json \
  --queries data/synthetic_lod/queries.json \
  --mask-dir data/synthetic_lod \
  --output-dir outputs/lodloc_v2_large_prior \
  --variant full \
  --prior-field prior_pose_large \
  --range-xy 70 \
  --range-z 18 \
  --count-xy 8 \
  --count-z 4

python method/lodloc_v2.py \
  --scene data/synthetic_lod/scene.json \
  --queries data/synthetic_lod/queries.json \
  --mask-dir data/synthetic_lod \
  --output-dir outputs/lodloc_v2_no_refine \
  --variant no_refine

python method/lodloc_v2.py \
  --scene data/synthetic_lod/scene.json \
  --queries data/synthetic_lod/queries.json \
  --mask-dir data/synthetic_lod \
  --output-dir outputs/lodloc_v2_no_select \
  --variant no_select

bash scripts/evaluate.sh
