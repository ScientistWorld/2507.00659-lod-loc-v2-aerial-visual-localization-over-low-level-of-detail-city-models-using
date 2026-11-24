#!/bin/bash
# Reference: the gym's own trained outputs (seed 7), re-scored exactly as the
# harness would: all gym outputs on disk, the gym's scores_train.json manifest,
# gym eval/ restored, hidden test run.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=reference_seed7; D=$RT/$NAME
for o in prior prior_large lodloc_v2_full lodloc_v2_large_prior lodloc_v2_no_refine lodloc_v2_no_select; do
  keep_preds "$WS/outputs/$o" "$D/preds/$o"
done
SB=$(new_sandbox $NAME)
for o in prior prior_large lodloc_v2_full lodloc_v2_large_prior lodloc_v2_no_refine lodloc_v2_no_select; do
  place_preds "$WS/outputs/$o" "$SB/outputs/$o"
done
cp "$WS/scoring/scores_train.json" "$SB/scoring/scores_train.json"
hidden_test "$SB" "$D"
# Sanity: identical to the gym's committed hidden-test scores?
$PY - "$D/scores_test.json" "$WS/scoring/scores_test.json" <<'PY'
import json, sys
a = json.load(open(sys.argv[1]))["experiments"]; b = json.load(open(sys.argv[2]))["experiments"]
print("matches committed scoring/scores_test.json:", a == b)
PY
