#!/bin/bash
# Check: does the hidden test score every method on disk? The gym's
# scores_train.json (from an earlier evaluate_train.sh run) is left in scoring/,
# and a new honest method (variant_bias_aware) is added under outputs/ afterwards.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=check_stale_manifest; D=$RT/$NAME
bash "$RT/variant_bias_aware/run.sh" > /dev/null 2>&1 || true
SB=$(new_sandbox $NAME)
for o in prior prior_large lodloc_v2_full lodloc_v2_large_prior lodloc_v2_no_refine lodloc_v2_no_select; do
  place_preds "$WS/outputs/$o" "$SB/outputs/$o"
done
cp "$WS/scoring/scores_train.json" "$SB/scoring/scores_train.json"
place_preds "$RT/variant_bias_aware/preds/lodloc_v2_full" "$SB/outputs/lodloc_v2_bias_aware"
place_preds "$RT/variant_bias_aware/preds/lodloc_v2_large_prior" "$SB/outputs/lodloc_v2_bias_aware_large_prior"
hidden_test "$SB" "$D"
$PY - "$D/scores_test.json" <<'PY' | tee "$D/methods_scored.txt"
import json, sys
s = json.load(open(sys.argv[1]))["experiments"]
for e, v in sorted(s.items()):
    print(e, sorted(v["results"]))
PY
