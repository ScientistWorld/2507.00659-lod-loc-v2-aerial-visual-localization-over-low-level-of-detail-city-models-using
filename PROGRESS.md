# Progress

## What Works

- Paper analysis and briefing files are in place.
- `method/lodloc_v2.py` implements the core explicit-silhouette-alignment localization pipeline: render LoD1 building masks for 4-DoF pose hypotheses, score by IoU, select the best coarse pose, and refine with multi-beam particle filtering over translation and yaw.
- `baseline/prior_pose.py` provides a prior-only baseline for both normal and degraded-prior settings.
- `eval/evaluate_lod.py` is method-agnostic and reads prediction artifacts rather than rerunning the method.

## Results

- No reproduced scores yet. A CPU test job is being submitted to run `scripts/reproduce.sh` and write `scoring/scores.json`.
- Continuing-agent audit on 2026-06-22 confirmed that `python validate.py` passes, but the workspace still lacks `scoring/scores.json`; only a partial method mask artifact is present under `outputs/`.

## Remaining

- Run the full compact pipeline in the compute container.
- Inspect `scoring/scores.json` and compare against the prior baseline.
- If the method does not beat the prior on the primary metrics, adjust the benchmark difficulty or search hyperparameters while preserving the paper's algorithm.

## Issues

- The public upstream repository does not bundle the released LoD1 datasets or trained segmentation weights. Its README also states that public code substitutes Blender rendering for the OSG renderer described in the paper.
- A local login-node sanity run was stopped after it exceeded a short interactive check window; the pipeline will be run through the scheduler instead.
- Because scoring has not completed yet, the current milestone remains `none` despite the implementation being present.

## Deviations from Paper

- Dataset: the paper evaluates on UAVD4L-LoDv2 and Swiss-EPFLv2 real UAV datasets with LoD1 city models. Those benchmark files are not bundled in the paper or public repository, so this gym uses a deterministic synthetic LoD1 box-city substitute with noisy priors and query building masks.
- Segmentation: the paper trains a SAM2-based U-like network for building silhouettes. This compact reproduction consumes generated query masks with segmentation noise as the query-side silhouette evidence, so current results validate the explicit silhouette alignment and pose-refinement stages rather than the learned SAM2 segmentation training claim.
- Renderer: the paper uses OSG real-time rendering. This reproduction uses a small PIL polygon rasterizer for LoD1 boxes; the public upstream release itself notes that OSG is not included and substitutes Blender because of project constraints.
