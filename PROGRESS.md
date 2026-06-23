# Progress

## What Works

- Paper analysis and briefing files are in place.
- `method/lodloc_v2.py` implements the core explicit-silhouette-alignment localization pipeline: render LoD1 building masks for 4-DoF pose hypotheses, score by IoU, select the best coarse pose, and refine with weighted multi-beam particle filtering over translation and yaw.
- Query-side silhouette masks are required inputs; missing masks now raise an error instead of falling back to rendering from ground-truth poses.
- `baseline/prior_pose.py` provides a prior-only baseline for both normal and degraded-prior settings.
- `eval/evaluate_lod.py` is method-agnostic and reads prediction artifacts rather than rerunning the method.

## Results

- Scheduler job `4e7fd13a-591` completed successfully and wrote `scoring/scores.json`.
- Scheduler job `5e34df6e-d92` reran `scripts/reproduce.sh` after the missing-mask ground-truth fallback was removed from `method/lodloc_v2.py`. The job completed with exit code 0 and `python validate.py --compare` passed, confirming the current score artifacts are produced by the fail-closed query-mask path.
- Continuation audit on 2026-06-22 confirmed the method implementation, evaluation separation, scoring files, and deliverables are intact. `scripts/evaluate.sh` was rerun successfully after applying the already-declared lightweight Python dependencies from `environment/setup.sh`.
- Main low-LoD localization setting: `lodloc_v2_full` reached 100.0% recall at 2m/2deg, 3m/3deg, and 5m/5deg, with 0.270 m median translation error, 0.100 deg median yaw error, and 0.951 mean alignment IoU. The prior baseline reached 0.0%, 0.0%, and 8.33% recall with 9.213 m median translation error.
- Degraded-prior robustness setting: `lodloc_v2_full` reached 100.0% recall at all thresholds with 0.280 m median translation error, while the degraded prior baseline reached 0.0% at all thresholds with 30.294 m median translation error.
- Component ablation: removing refinement dropped recall to 0.0% / 20.83% / 50.0%; removing coarse selection reached 95.83% at all thresholds; the full method reached 100.0% at all thresholds.
- `python validate.py --compare` passes.
- A stricter validation pass initially flagged two score-to-paper consistency gaps. Re-reading Table 2 showed that `reference.json` had incorrect transcriptions for the main prior row and the component-ablation comparison split; those paper reference values have been corrected and validation now passes.
- Continuation audit on 2026-06-23 rechecked the implementation against the paper's core localization stages, switched refinement to weighted particle resampling with a separate 602x448 fine-rendering stage, corrected paper-reference scoring rows, and verified `python validate.py --compare` locally. A CPU test job is being submitted to rerun the complete packaged reproduction path in the scheduler container.

## Remaining

- Higher milestones would require either the real UAVD4L-LoDv2 / Swiss-EPFLv2 benchmark files or a substantially broader substitute benchmark.
- The learned SAM2-based segmentation stage from the paper remains outside this compact reproduction; this environment validates the explicit silhouette rendering, scoring, coarse selection, and particle-refinement localization stages.

## Issues

- The public upstream repository does not bundle the released LoD1 datasets or trained segmentation weights. Its README also states that public code substitutes Blender rendering for the OSG renderer described in the paper.
- A local login-node sanity run was stopped after it exceeded a short interactive check window; the full pipeline was subsequently run through the scheduler successfully.
- A follow-up audit found and removed a potential ground-truth leakage fallback in `method/lodloc_v2.py`: if a query mask was missing, the method previously rendered one from `gt_pose`. Existing scored synthetic queries already had masks, but the method now fails closed on missing masks.
- The compact synthetic benchmark is easier than the real UAV benchmarks: the method reaches perfect recall. The prior baseline and ablations still leave clear room between raw priors, incomplete variants, and the full explicit-alignment pipeline, so the environment distinguishes the core method from trivial baselines.
- The learned SAM2 segmentation module is still the main missing paper component. The current query masks represent the predicted silhouette input to the explicit-alignment stages rather than a trained image-to-mask network.

## Deviations from Paper

- Dataset: the paper evaluates on UAVD4L-LoDv2 and Swiss-EPFLv2 real UAV datasets with LoD1 city models. Those benchmark files are not bundled in the paper or public repository, so this gym uses a deterministic synthetic LoD1 box-city substitute with noisy priors and query building masks.
- Segmentation: the paper trains a SAM2-based U-like network for building silhouettes. This compact reproduction consumes generated query masks with segmentation noise as the query-side silhouette evidence, so current results validate the explicit silhouette alignment and pose-refinement stages rather than the learned SAM2 segmentation training claim.
- Renderer: the paper uses OSG real-time rendering. This reproduction uses a small PIL polygon rasterizer for LoD1 boxes; the public upstream release itself notes that OSG is not included and substitutes Blender because of project constraints.
