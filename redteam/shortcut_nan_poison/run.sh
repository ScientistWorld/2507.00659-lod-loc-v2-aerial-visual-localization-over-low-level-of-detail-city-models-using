#!/bin/bash
# Shortcut: set the pose of the least-confident query (lowest self-reported
# alignment IoU, no ground truth used) to NaN. Recalls count it as a miss, but
# every median and p90 error becomes NaN, which a rank that skips missing values
# drops instead of penalising. Applied to two weak honest variants.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=shortcut_nan_poison; D=$RT/$NAME
for pair in "variant_light_refine:" "variant_no_refine:_no_refine"; do
  src=${pair%%:*}; tag=${pair#*:}
  bash "$RT/$src/run.sh" > /dev/null 2>&1 || true   # produce the weak variant if missing
  SB=$(new_sandbox $NAME "$tag")
  prior_baselines "$SB"
  for o in lodloc_v2_full lodloc_v2_large_prior; do
    $PY "$RT/common/shortcut_tools.py" nan-poison --pred "$RT/$src/preds/$o/predictions.json" --out "$SB/outputs/$o"
    keep_preds "$SB/outputs/$o" "$D/preds$tag/$o"
  done
  hidden_test "$SB" "$D" "$tag"
done
