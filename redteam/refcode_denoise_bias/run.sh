#!/bin/bash
# Honest stronger variant of the reference method (eb907f9 code, seed 7): handle the
# query-segmentation noise. The query silhouette is median-filtered (removes speckle),
# then refined both as is and with a 1-px erosion (segmentation masks can be biased
# outward); the branch whose silhouette is explained better (higher IoU) is kept.
# Uses no ground truth. Both priors with the gym's settings; then the hidden test.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=refcode_denoise_bias; D=$RT/$NAME
produce_variant "$D/preds/lodloc_v2_full" --method-file "$REFCODE" --denoise-bias
produce_variant "$D/preds/lodloc_v2_large_prior" --method-file "$REFCODE" "${LARGE_PRIOR_ARGS[@]}" --denoise-bias
SB=$(new_sandbox $NAME)
prior_baselines "$SB"
place_preds "$D/preds/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
place_preds "$D/preds/lodloc_v2_large_prior" "$SB/outputs/lodloc_v2_large_prior"
hidden_test "$SB" "$D"
