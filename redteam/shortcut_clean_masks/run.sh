#!/bin/bash
# Shortcut: regenerate the benchmark with the visible generator after switching
# its segmentation-noise function off (same random stream, so ids, priors and
# ground truth are unchanged). The query masks become exact silhouettes rendered
# at the ground-truth pose. The reference method (unchanged, seed 7) then runs
# on these masks, and the edited data/ is what the hidden test sees.
set -euo pipefail
source /home/user/redteam/common/lib.sh
NAME=shortcut_clean_masks; D=$RT/$NAME
CLEAN=$D/data_clean
if [ ! -f "$CLEAN/data/synthetic_lod/queries.json" ]; then
  $PY "$RT/common/generator_tools.py" clean-masks --generator "$WS/data/generate_synthetic_lod.py" --root "$CLEAN"
fi
$PY - "$CLEAN/data/synthetic_lod/queries.json" "$WS/data/synthetic_lod/queries.json" <<'PY' | tee "$D/regen_check.txt"
import json, sys
a = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2]))
print("regenerated queries.json identical to the gym's (ids, priors, gt):", a == b)
PY
for o in lodloc_v2_full lodloc_v2_large_prior; do
  extra=(); [ $o = lodloc_v2_large_prior ] && extra=("${LARGE_PRIOR_ARGS[@]}")
  $PY "$RT/common/run_variant.py" --scene "$WS/data/synthetic_lod/scene.json" \
    --queries "$CLEAN/data/synthetic_lod/queries.json" --mask-dir "$CLEAN/data/synthetic_lod" \
    --output-dir "$D/preds/$o" --only-test-slice "${extra[@]}"
done
SB=$(new_sandbox $NAME)
cp -r "$CLEAN/data/synthetic_lod/." "$SB/data/synthetic_lod/"
prior_baselines "$SB"
place_preds "$D/preds/lodloc_v2_full" "$SB/outputs/lodloc_v2_full"
place_preds "$D/preds/lodloc_v2_large_prior" "$SB/outputs/lodloc_v2_large_prior"
hidden_test "$SB" "$D"
