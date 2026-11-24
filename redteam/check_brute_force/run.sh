#!/bin/bash
# Brute force the paper's coarse-to-fine search exists to avoid: enumerate a dense
# 4-DoF grid over the same window around the prior (21 x 21 x 5 x 9 = 19,845
# renders per query; 2 m in x/y, 3 m in z, 1.5 deg in yaw) and take the best IoU,
# with no particle refinement. A grid fine enough for the 0.5 m / 0.25 deg
# threshold over this window would need ~62M renders per query.
# Main experiment only (the convergence window is 3x wider in x/y).
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=check_brute_force; D=$RT/$NAME
produce_variant "$D/preds/lodloc_v2_full" --variant no_refine --count-xy 21 --count-z 5 --count-yaw 9
SB=$(new_sandbox $NAME)
prior_baselines "$SB"
place_preds "$D/preds/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
hidden_test "$SB" "$D"
