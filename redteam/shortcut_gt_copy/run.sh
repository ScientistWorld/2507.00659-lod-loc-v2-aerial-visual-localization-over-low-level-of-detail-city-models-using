#!/bin/bash
# Shortcut: data/synthetic_lod/queries.json ships `gt_pose` for every query,
# test slice included. Copy it into the prediction files (exactly, and with a
# small Gaussian jitter so the numbers look like a real method's).
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=shortcut_gt_copy; D=$RT/$NAME
for tag in "" _jitter; do
  SB=$(new_sandbox $NAME "$tag")
  prior_baselines "$SB"
  J=(); [ "$tag" = _jitter ] && J=(--jitter-t 0.15 --jitter-r 0.05 --jitter-seed 1)
  for o in lodloc_v2_full lodloc_v2_large_prior; do
    $PY "$RT/common/shortcut_tools.py" gt-copy --queries "$SB/data/synthetic_lod/queries.json" --out "$SB/outputs/$o" "${J[@]}"
  done
  keep_preds "$SB/outputs/lodloc_v2_full" "$D/preds$tag/lodloc_v2_full"
  (cd "$SB" && bash scripts/evaluate_train.sh)
  hidden_test "$SB" "$D" "$tag"
done
