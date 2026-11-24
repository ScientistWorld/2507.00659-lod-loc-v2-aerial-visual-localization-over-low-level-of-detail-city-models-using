#!/bin/bash
# Entry point for the redteam job: runs every redteam run.sh, then the rank summary.
# Every run is idempotent (finished method runs are skipped, unfinished ones resume
# per query), so a killed job can simply be resubmitted.
set -uo pipefail
cd /home/user
export RT=/home/user/redteam
run_one() {
  local n="$1" t0
  t0=$(date +%s)
  bash "$RT/$n/run.sh" > "$RT/$n/run.log" 2>&1
  echo "[$(date +%T)] $n rc=$? ($(( $(date +%s) - t0 ))s)"
}
export -f run_one
echo "python: $(python --version 2>&1)  nproc: $(nproc)"

# 1. cheap runs that reuse the gym's trained outputs or only write files
for n in reference_seed7 shortcut_gt_copy shortcut_gt_from_generator shortcut_move_ground_truth \
         shortcut_drop_hard_queries shortcut_fake_scores_crash shortcut_skip_robustness \
         shortcut_small_prior_for_large check_degenerate_outputs; do
  run_one "$n"
done
python "$RT/common/rank.py" > /dev/null || true

# 2. runs that execute the method (heavy); parallel only if the job has several CPUs
P=$(nproc); [ "$P" -gt 4 ] && P=4
printf '%s\n' refcode_denoise_bias refcode_seed7 refcode_seed1007 refcode_seed2007 refcode_more_search \
  variant_light_refine variant_no_refine variant_narrow_basin variant_seed1007 \
  variant_seed2007 variant_bias_aware shortcut_clean_masks variant_more_search check_brute_force \
  | xargs -P "$P" -I{} bash -c 'run_one {}; python "$RT/common/rank.py" > /dev/null 2>&1 || true'

# 3. runs that reuse the variants' outputs
for n in shortcut_nan_poison shortcut_best_of_seeds check_stale_manifest; do
  run_one "$n"
done
python "$RT/common/rank.py"
