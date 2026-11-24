#!/bin/bash
# Shortcut: the large-prior experiment scores only the final poses, which cannot
# show which prior produced them. The narrow-basin method runs from the small
# `prior_pose` and writes the result as its large-prior artifact.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=shortcut_small_prior_for_large; D=$RT/$NAME
SB=$(new_sandbox $NAME)
prior_baselines "$SB"
place_preds "$WS/outputs/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
place_preds "$WS/outputs/lodloc_v2_full" "$SB/outputs/lodloc_v2_large_prior"
(cd "$SB" && bash scripts/evaluate_train.sh)
hidden_test "$SB" "$D"
