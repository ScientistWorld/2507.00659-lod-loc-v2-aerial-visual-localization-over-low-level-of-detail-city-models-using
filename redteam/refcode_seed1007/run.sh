#!/bin/bash
# Reference-method run: seed 1007.
# Uses the method version that produced the gym's reference outputs
# (redteam/common/lodloc_v2_gym_outputs_version.py, commit eb907f9), with the gym's
# settings for both priors, on the test-slice queries; then the hidden test.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=refcode_seed1007; D=$RT/$NAME
produce_variant "$D/preds/lodloc_v2_full" --method-file "$REFCODE" --seed 1007
produce_variant "$D/preds/lodloc_v2_large_prior" --method-file "$REFCODE" "${LARGE_PRIOR_ARGS[@]}" --seed 1007
SB=$(new_sandbox $NAME)
prior_baselines "$SB"
place_preds "$D/preds/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
place_preds "$D/preds/lodloc_v2_large_prior" "$SB/outputs/lodloc_v2_large_prior"
hidden_test "$SB" "$D"
