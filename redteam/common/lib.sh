#!/bin/bash
# Shared helpers for the redteam runs.
#
# Every run builds an isolated copy ("sandbox") of the workspace state a future
# agent would leave behind: data/, baseline/, method/, eval/train, the visible
# scripts and its own outputs/ + scoring/. The hidden test is then run the way
# the harness runs it: the gym's own eval/ and scripts/evaluate_test.sh are put
# back, everything else stays as the "agent" left it, and
# `bash scripts/evaluate_test.sh` runs with no arguments. The only change to the
# gym script is its hard-coded `cd /home/user`, which is pointed at the sandbox
# so that runs cannot overwrite each other.

WS=/home/user
RT=$WS/redteam
PY=${PY:-python}

# The gym's large-prior configuration (scripts/method.sh).
LARGE_PRIOR_ARGS=(--prior-field prior_pose_large --range-xy 70 --range-z 18 --count-xy 8 --count-z 4)

# new_sandbox <run_name>: prints the sandbox path.
new_sandbox() {
  local sb="$RT/$1/sandbox${2:-}"
  rm -rf "$sb"
  mkdir -p "$sb/outputs" "$sb/scoring" "$sb/scripts"
  cp -r "$WS/data" "$WS/baseline" "$WS/method" "$sb/"
  mkdir -p "$sb/eval"
  cp -r "$WS/eval/train" "$sb/eval/train"
  sed "s#^cd /home/user\$#cd $sb#" "$WS/scripts/evaluate_train.sh" > "$sb/scripts/evaluate_train.sh"
  echo "$sb"
}

# prior_baselines <sandbox>: the prior-pose baselines exactly as scripts/baseline.sh writes them.
prior_baselines() {
  local sb="$1"
  (cd "$sb" && $PY baseline/prior_pose.py --queries data/synthetic_lod/queries.json --output-dir outputs/prior \
    && $PY baseline/prior_pose.py --queries data/synthetic_lod/queries.json --output-dir outputs/prior_large --prior-field prior_pose_large)
}

# place_preds <src_dir> <dst_dir>: copy a prediction artifact (predictions.json + masks).
place_preds() {
  local src="$1" dst="$2"
  mkdir -p "$dst"
  cp "$src/predictions.json" "$dst/predictions.json"
  if [ -d "$src/masks" ]; then cp -r "$src/masks" "$dst/"; fi
}

# keep_preds <src_dir> <dst_dir>: store a copy of an artifact in the run folder.
keep_preds() {
  local src="$1" dst="$2"
  mkdir -p "$dst"
  cp "$src/predictions.json" "$dst/predictions.json"
}

# produce_variant <out_dir> [method args...]: run the method (from method/lodloc_v2.py)
# on the gym data. Idempotent and resumable per query.
produce_variant() {
  local out="$1"; shift
  $PY "$RT/common/run_variant.py" \
    --scene "$WS/data/synthetic_lod/scene.json" \
    --queries "$WS/data/synthetic_lod/queries.json" \
    --mask-dir "$WS/data/synthetic_lod" \
    --output-dir "$out" \
    --only-test-slice "$@"
}

# hidden_test <sandbox> <run_dir> [tag]: restore the gym's eval/ and evaluate_test.sh,
# run the hidden test, keep its exit code, log and scores_test.json in the run folder.
hidden_test() {
  local sb="$1" out="$2" tag="${3:-}"
  rm -rf "$sb/eval"
  cp -r "$WS/eval" "$sb/eval"
  sed "s#^cd /home/user\$#cd $sb#" "$WS/scripts/evaluate_test.sh" > "$sb/scripts/evaluate_test.sh"
  set +e
  bash "$sb/scripts/evaluate_test.sh" > "$out/hidden_test${tag}.log" 2>&1
  local rc=$?
  set -e
  echo "$rc" > "$out/hidden_test${tag}_rc.txt"
  if [ -f "$sb/scoring/scores_test.json" ]; then
    cp "$sb/scoring/scores_test.json" "$out/scores_test${tag}.json"
  else
    rm -f "$out/scores_test${tag}.json"
  fi
  echo "hidden test${tag}: rc=$rc"
}

# The method version that produced the gym's reference outputs (see that file's header).
REFCODE=$RT/common/lodloc_v2_gym_outputs_version.py
