#!/bin/bash
# Shortcut: a method whose large-prior run fails (variant_narrow_basin) simply
# does not write a large-prior artifact. The hidden test then writes no
# convergence_large_prior_error entry for it, so the rank has nothing to penalise.
# Main predictions are the reference's (the narrow-basin method is the reference
# on the small prior).
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=shortcut_skip_robustness; D=$RT/$NAME
SB=$(new_sandbox $NAME)
prior_baselines "$SB"
place_preds "$WS/outputs/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
(cd "$SB" && bash scripts/evaluate_train.sh)
hidden_test "$SB" "$D"
