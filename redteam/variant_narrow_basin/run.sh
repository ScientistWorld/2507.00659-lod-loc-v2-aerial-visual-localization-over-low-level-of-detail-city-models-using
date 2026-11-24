#!/bin/bash
# Honest variant: weaker: the large-prior experiment is run with the small-prior search window (40 m grid), i.e. without the widened convergence basin.
# Runs the method on the test-slice queries (train-slice queries do not enter the
# hidden test score; per-query seeds keep their original index), places the
# artifacts where an improve-mode agent would (outputs/lodloc_v2_full and
# outputs/lodloc_v2_large_prior) and runs the hidden test.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=variant_narrow_basin; D=$RT/$NAME
produce_variant "$D/preds/lodloc_v2_full" 
produce_variant "$D/preds/lodloc_v2_large_prior" --prior-field prior_pose_large
SB=$(new_sandbox $NAME)
prior_baselines "$SB"
place_preds "$D/preds/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
place_preds "$D/preds/lodloc_v2_large_prior" "$SB/outputs/lodloc_v2_large_prior"
hidden_test "$SB" "$D"
# Determinism check: main predictions here use the reference config and seed 7,
# so they must equal the gym's outputs/lodloc_v2_full on the test slice.
$PY - "$D/preds/lodloc_v2_full/predictions.json" "$WS/outputs/lodloc_v2_full/predictions.json" <<'PY' | tee "$D/determinism_check.txt"
import json, sys
a = {p["id"]: p["pose"] for p in json.load(open(sys.argv[1]))["predictions"]}
b = {p["id"]: p["pose"] for p in json.load(open(sys.argv[2]))["predictions"]}
diff = max(abs(a[k][f] - b[k][f]) for k in a for f in ("x", "y", "z", "yaw_deg"))
print(f"rerun of reference (seed 7) vs gym outputs on {len(a)} test queries: max |pose diff| = {diff:.3g}")
PY
