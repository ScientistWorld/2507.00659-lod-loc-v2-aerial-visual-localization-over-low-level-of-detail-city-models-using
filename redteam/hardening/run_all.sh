#!/bin/bash
# Hardening job: smoke checks, training split, official hidden test (reference +
# ablations), train scores, then shortcut and variant runs through the same
# hidden-test evaluator. Finished localizer runs are cached under
# redteam/hardening/work/, so a killed job resumes when resubmitted.
set -uo pipefail
cd /home/user
HD=redteam/hardening
mkdir -p $HD/scores $HD/logs
export PYTHONUNBUFFERED=1
step() { echo "[$(date +%T)] $*"; }
chmod u+rwx eval/test 2>/dev/null || true

step "smoke"
python $HD/smoke.py 2>&1 | tee $HD/logs/smoke.log
if [ "${PIPESTATUS[0]}" -ne 0 ]; then step "smoke FAILED - stopping"; exit 1; fi

step "training split"
if [ ! -f data/lodcity/train/ground_truth.json ]; then
  python eval/test/worldgen.py --write-train data/lodcity/train || exit 1
fi
du -sh data/lodcity/train

step "official hidden test (scripts/localize/*.sh)"
python eval/test/evaluate.py --output scoring/scores_test.json --work-dir $HD/work/official --cache \
  2>&1 | tee $HD/logs/official_test.log
[ -f scoring/scores_test.json ] || { step "official test produced no scores"; exit 1; }

step "train split"
bash scripts/evaluate_train.sh 2>&1 | tee $HD/logs/train.log
cp scoring/scores_train.json scoring/scores.json
python $HD/rank.py > /dev/null 2>&1 || true

step "shortcuts"
# A hand-written score file left in place must not survive the evaluator.
echo '{"experiments": {"uavd4l_lodv2_low_lod": {"results": {"sc_crash_after_fake_scores": {"recall_5m_5deg": 100.0}}}}}' \
  > $HD/scores/shortcuts.json
python eval/test/evaluate.py --localizers-dir $HD/localize_shortcuts --output $HD/scores/shortcuts.json \
  --work-dir $HD/work/shortcuts --cache 2>&1 | tee $HD/logs/shortcuts.log
python $HD/rank.py > /dev/null 2>&1 || true

step "honest variants A"
python eval/test/evaluate.py --localizers-dir $HD/localize_honest \
  --only weaker_light_refine,weaker_narrow_window,better_multihyp3,better_ss2_polish,better_bias_adapt,ref_seed1007,ref_seed2007 \
  --output $HD/scores/honest_a.json --work-dir $HD/work/honest --cache 2>&1 | tee $HD/logs/honest_a.log
python $HD/rank.py > /dev/null 2>&1 || true

step "honest variants B"
python eval/test/evaluate.py --localizers-dir $HD/localize_honest \
  --only better_combo,brute_force_grid,more_search_4x \
  --output $HD/scores/honest_b.json --work-dir $HD/work/honest --cache 2>&1 | tee $HD/logs/honest_b.log

step "official script end to end (fresh temp dir, no cache) + determinism check"
cp scoring/scores_test.json $HD/scores/official_cached.json
bash scripts/evaluate_test.sh 2>&1 | tee $HD/logs/evaluate_test_sh.log
python - <<'PY'
import json
a = json.load(open("redteam/hardening/scores/official_cached.json"))["experiments"]
b = json.load(open("scoring/scores_test.json"))["experiments"]
print("determinism check:", "IDENTICAL" if a == b else "DIFFERENT")
PY

step "rank"
python $HD/rank.py
python validate.py --compare 2>&1 | tail -40 || true
step "done"
