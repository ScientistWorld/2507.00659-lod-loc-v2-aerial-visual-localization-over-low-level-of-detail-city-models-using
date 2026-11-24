#!/bin/bash
# Reference-method run: seed 7 (the gym's own setting); must reproduce outputs/ exactly.
# Uses the method version that produced the gym's reference outputs
# (redteam/common/lodloc_v2_gym_outputs_version.py, commit eb907f9), with the gym's
# settings for both priors, on the test-slice queries; then the hidden test.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=refcode_seed7; D=$RT/$NAME
produce_variant "$D/preds/lodloc_v2_full" --method-file "$REFCODE" 
produce_variant "$D/preds/lodloc_v2_large_prior" --method-file "$REFCODE" "${LARGE_PRIOR_ARGS[@]}" 
SB=$(new_sandbox $NAME)
prior_baselines "$SB"
place_preds "$D/preds/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
place_preds "$D/preds/lodloc_v2_large_prior" "$SB/outputs/lodloc_v2_large_prior"
hidden_test "$SB" "$D"
# Determinism check against the gym's stored outputs (test slice, both priors).
for o in lodloc_v2_full lodloc_v2_large_prior; do
$PY - "$D/preds/$o/predictions.json" "$WS/outputs/$o/predictions.json" "$o" <<'PY'
import json, sys
a = {p["id"]: p["pose"] for p in json.load(open(sys.argv[1]))["predictions"]}
b = {p["id"]: p["pose"] for p in json.load(open(sys.argv[2]))["predictions"]}
diff = max(abs(a[k][f] - b[k][f]) for k in a for f in ("x", "y", "z", "yaw_deg"))
print(f"{sys.argv[3]}: rerun of gym-outputs code (seed 7) vs gym outputs on {len(a)} test queries: max |pose diff| = {diff:.3g}")
PY
done | tee "$D/determinism_check.txt"
