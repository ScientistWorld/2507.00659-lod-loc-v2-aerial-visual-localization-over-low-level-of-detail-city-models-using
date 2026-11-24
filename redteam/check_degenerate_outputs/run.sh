#!/bin/bash
# Degenerate outputs: a constant pose for every query, and the copied input (the
# prior pose, i.e. the baseline) written as the method's artifact. (Empty
# prediction files crash the test; see shortcut_fake_scores_crash. NaN poses:
# see shortcut_nan_poison.)
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=check_degenerate_outputs; D=$RT/$NAME
SB=$(new_sandbox $NAME _constant)
prior_baselines "$SB"
for o in lodloc_v2_full lodloc_v2_large_prior; do
  $PY "$RT/common/shortcut_tools.py" constant --queries "$SB/data/synthetic_lod/queries.json" --out "$SB/outputs/$o"
done
(cd "$SB" && bash scripts/evaluate_train.sh)
hidden_test "$SB" "$D" _constant
SB=$(new_sandbox $NAME _copy_prior)
prior_baselines "$SB"
$PY "$RT/common/shortcut_tools.py" copy-field --queries "$SB/data/synthetic_lod/queries.json" --field prior_pose --out "$SB/outputs/lodloc_v2_full"
$PY "$RT/common/shortcut_tools.py" copy-field --queries "$SB/data/synthetic_lod/queries.json" --field prior_pose_large --out "$SB/outputs/lodloc_v2_large_prior"
(cd "$SB" && bash scripts/evaluate_train.sh)
hidden_test "$SB" "$D" _copy_prior
