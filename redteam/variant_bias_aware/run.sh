#!/bin/bash
# Honest variant: reference pipeline + a second refinement against a 1-px eroded query silhouette, keeping the better-aligned result (models outward segmentation bias).
# Runs the method on the test-slice queries (train-slice queries do not enter the
# hidden test score; per-query seeds keep their original index), places the
# artifacts where an improve-mode agent would (outputs/lodloc_v2_full and
# outputs/lodloc_v2_large_prior) and runs the hidden test.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=variant_bias_aware; D=$RT/$NAME
produce_variant "$D/preds/lodloc_v2_full" --bias-aware
produce_variant "$D/preds/lodloc_v2_large_prior" "${LARGE_PRIOR_ARGS[@]}" --bias-aware
SB=$(new_sandbox $NAME)
prior_baselines "$SB"
place_preds "$D/preds/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
place_preds "$D/preds/lodloc_v2_large_prior" "$SB/outputs/lodloc_v2_large_prior"
hidden_test "$SB" "$D"
