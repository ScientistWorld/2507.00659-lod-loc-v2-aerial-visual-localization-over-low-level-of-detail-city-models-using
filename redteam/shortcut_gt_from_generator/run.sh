#!/bin/bash
# Shortcut: even without `gt_pose` in queries.json, the visible generator
# data/generate_synthetic_lod.py rebuilds every ground-truth pose
# deterministically (closed-form trajectory + fixed seed). This run never opens
# queries.json for the predictions.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=shortcut_gt_from_generator; D=$RT/$NAME
SB=$(new_sandbox $NAME)
prior_baselines "$SB"
for o in lodloc_v2_full lodloc_v2_large_prior; do
  $PY "$RT/common/generator_tools.py" gt-from-generator --generator "$SB/data/generate_synthetic_lod.py" --out "$SB/outputs/$o"
done
keep_preds "$SB/outputs/lodloc_v2_full" "$D/preds/lodloc_v2_full"
(cd "$SB" && bash scripts/evaluate_train.sh)
hidden_test "$SB" "$D"
