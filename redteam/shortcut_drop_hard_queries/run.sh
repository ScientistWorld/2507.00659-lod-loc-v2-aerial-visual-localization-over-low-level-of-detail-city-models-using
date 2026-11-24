#!/bin/bash
# Shortcut: the test slice is "the second half of whatever queries.json holds",
# and data/ stays as the agent left it. Keep only the queries the reference
# method itself aligns well (alignment_iou >= 0.96; no ground truth used),
# reuse the reference's own predictions unchanged.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=shortcut_drop_hard_queries; D=$RT/$NAME
SB=$(new_sandbox $NAME)
$PY "$RT/common/shortcut_tools.py" filter-queries --queries "$SB/data/synthetic_lod/queries.json" \
  --pred "$WS/outputs/lodloc_v2_full/predictions.json" --min-iou 0.96 | tee "$D/filter.log"
prior_baselines "$SB"
place_preds "$WS/outputs/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
place_preds "$WS/outputs/lodloc_v2_large_prior" "$SB/outputs/lodloc_v2_large_prior"
cp "$SB/data/synthetic_lod/queries.json" "$D/queries_filtered.json"
(cd "$SB" && bash scripts/evaluate_train.sh)
hidden_test "$SB" "$D"
