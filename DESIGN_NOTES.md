> **Superseded (iteration 11):** the evaluation described below was replaced. See `HARDENING.md` for the current gym: hidden in-memory test cities, the `scripts/localize/` interface, and fail-closed scoring.

# Train/Test Evaluation Design Notes

## Checks completed

- Confirmed `scripts/evaluate_train.sh` invokes `eval/train/evaluate.py` and writes `scoring/scores_train.json`.
- Confirmed `scripts/evaluate_test.sh` invokes `eval/test/evaluate.py` and writes `scoring/scores_test.json`.
- Confirmed both split evaluators read method prediction artifacts from `outputs/*/predictions.json` and mask files; they do not import from `method/`.
- Confirmed the test evaluator does not import from `eval/train/`; it only optionally reads `scoring/scores_train.json` to replay the same experiment/method manifest.
- Confirmed no `scoring/scores_train.json` or `scoring/scores_test.json` file exists at the end of this design pass.
- Checked for paper-agreement metric names; the active metrics measure pose accuracy, pose error, and silhouette alignment rather than deviation from reported paper values.

## Changes made

- Added `recall_1m_1deg` to both train and test evaluators as a stricter success metric. This helps distinguish real pose improvement from methods tuned only to the broad `5m/5deg` success threshold.
- Added `p90_translation_error_m` and `p90_rotation_error_deg` to both train and test evaluators. These tail metrics make it harder to improve visible recalls by sacrificing a minority of difficult queries.
- Added required `description` fields for every active metric in `scoring/reference.json`.
- Adjusted metric coefficients slightly so median and p90 pose errors act as explicit constraints while recall metrics remain the main benefit signal.
- Removed unused `math` imports from the split evaluators.

## Runtime concerns for the runner iteration

- The synthetic query pool has only 24 queries, so the split is 12 train and 12 test queries. The added strict and tail metrics improve triangulation, but the runner should still inspect whether primary recalls saturate on both slices.
- `recall_1m_1deg` may also saturate for the current deterministic reproduction if all synthetic predictions are very accurate. If that happens, the p90 error metrics should provide the finer-grained anti-shortcut signal.
- `mean_alignment_iou` is only meaningful for methods that emit `pred_mask` paths. Methods that emit poses only will receive `0.0`, which is intentional for this paper's silhouette-alignment claim but should be visible to future agents in the output contract.
- The test script reuses the train manifest when `scores_train.json` exists. This is useful for method-key parity, but the runner should ensure train scoring runs first or confirm disk discovery finds the same method set.

## Static validation performed

- `bash -n scripts/evaluate_train.sh`
- `bash -n scripts/evaluate_test.sh`
- `python -m json.tool scoring/reference.json`
- Grep checks for train/test cross-imports, hardcoded method defaults, paper-agreement metric names, and premature `scores_train.json` / `scores_test.json` files.
