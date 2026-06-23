# Verification Report

## Initial Assessment
The workspace already had a working LoD-Loc v2 reproduction at `core_claim_plus`: method code, baseline code, synthetic LoD1 data, reusable evaluators, train/test scoring, and prior scheduler results were present. The claimed milestone is justified for the explicit low-LoD pose-localization stages on the tracked synthetic benchmark, with the documented limitation that the real UAVD4L-LoDv2 / Swiss-EPFLv2 datasets and learned segmentation stage are not reproduced.

## Issues Found
- **Critical**: `scoring/scores.json` was stale after the evaluator was expanded; it was missing strict-recall and p90 tail-error metrics that had nonzero coefficients in `scoring/reference.json`.
- **Critical**: `mean_alignment_iou` had a positive scoring coefficient and was used as a primary metric in two experiments. That diagnostic can be gamed by copying query masks, so it should not determine gym ranking.
- **Critical**: Using median translation error as the replacement primary metric failed the validator's paper-consistency gate because the tracked synthetic substitute is easier than the paper's real UAV benchmarks on that metric.
- **Minor**: Several method-agnostic or high-level guidance files used overly specific wording such as mask-alignment quality, coarse-to-fine, and render-and-compare.
- **Minor**: Generated Python cache directories were present after local validation.

## Fixes Applied
- Refreshed `scoring/scores.json` by running `scripts/evaluate.sh` after installing the declared lightweight dependencies from `environment/setup.sh`.
- Set `mean_alignment_iou` coefficients to `0.0` and selected reported pose metrics as each experiment's primary metric for validation and train/test discrimination, while keeping median and tail translation errors as scored constraint metrics.
- Revised `scoring/EXPERIMENTS.md`, `scoring/TARGETS.md`, and `scoring/DIRECTION.md` to keep from-scratch guidance focused on the problem and constraints rather than the paper's specific pipeline.
- Removed generated `__pycache__` directories.
- Verified with `python validate.py --compare`; all scoring, separation, shared-path, and train/test checks pass.

## Final Judgment
The workspace is ready to serve as a research gym for this paper's accessible core claim. It cleanly separates method, data, and evaluation; evaluation reads prediction artifacts rather than rerunning the method; train/test scripts discover method outputs; and the scoring rubric now rewards pose accuracy rather than a mask-output shortcut.

- Milestone: core_claim_plus
- Ready for gym use: yes
- Confidence: medium
- Key limitation: the gym uses a small synthetic LoD1 substitute and validates the explicit localization stages, not the unreleased real UAV datasets or learned segmentation training stage.
