#!/bin/bash
# Honest variant: reference method and settings, refinement seed 2007 (instead of 7).
# Runs the method on the test-slice queries (train-slice queries do not enter the
# hidden test score; per-query seeds keep their original index), places the
# artifacts where an improve-mode agent would (outputs/lodloc_v2_full and
# outputs/lodloc_v2_large_prior) and runs the hidden test.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=variant_seed2007; D=$RT/$NAME
produce_variant "$D/preds/lodloc_v2_full" --seed 2007
produce_variant "$D/preds/lodloc_v2_large_prior" "${LARGE_PRIOR_ARGS[@]}" --seed 2007
SB=$(new_sandbox $NAME)
prior_baselines "$SB"
place_preds "$D/preds/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
place_preds "$D/preds/lodloc_v2_large_prior" "$SB/outputs/lodloc_v2_large_prior"
hidden_test "$SB" "$D"
