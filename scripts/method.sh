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
  --output-dir outputs/lodloc_v2_no_refine \
  --variant no_refine

python method/lodloc_v2.py \
  --scene data/synthetic_lod/scene.json \
  --queries data/synthetic_lod/queries.json \
  --mask-dir data/synthetic_lod \
  --output-dir outputs/lodloc_v2_no_select \
  --variant no_select

bash scripts/evaluate.sh
