# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-06-22 22:16] - none
- Started from a partially initialized workspace for paper 2507.00659.
- Read the LoD-Loc v2 paper markdown and identified the core method: query building silhouettes, LoD silhouette rendering, 4-DoF IoU cost-volume selection, and multi-beam particle-filter refinement.

### [2026-06-22 22:35] - method_runs
- Implemented a compact LoD1-box renderer and explicit silhouette-alignment method in `method/lodloc_v2.py`.
- Added deterministic synthetic LoD1 scene/query generation, a prior-pose baseline, and method-agnostic evaluation over prediction artifacts.
- The method runs end-to-end on the synthetic benchmark and writes prediction JSON plus rendered masks.

### [2026-06-22 22:54] - core_claim
- Ran the full pipeline through scheduler job `4e7fd13a-591`.
- The full LoD-Loc v2 pipeline substantially outperformed the raw prior baseline on the low-LoD localization setting.
- `scripts/evaluate.sh` wrote `scoring/scores.json`, and `python validate.py --compare` passed.

### [2026-06-22 23:04] - core_claim_plus
- Added and scored additional settings: degraded-prior convergence and component ablations for no-refine and no-select variants.
- Confirmed evaluation separation: `eval/` and `data/` do not import from `method/`, and evaluation reads prediction artifacts rather than rerunning the method.
- Documented deviations from the paper: real UAVD4L-LoDv2/Swiss-EPFLv2 data and trained SAM2 segmentation weights are unavailable, so this gym validates the explicit silhouette-alignment localization stages on a deterministic synthetic LoD1 substitute.

### [2026-06-22 23:52] - core_claim_plus
- Audited the continuation workspace and kept the milestone at `core_claim_plus` rather than restoring `secondary_claims`, because the learned SAM2 segmentation stage is not reproduced.
- Removed a potential ground-truth leakage fallback from the method: missing query masks now fail closed instead of being rendered from ground-truth poses.
- Scheduler job `5e34df6e-d92` reran the full reproduction after that fix and passed `python validate.py --compare`.

### [2026-06-23 00:20] - core_claim_plus
- Re-read the paper's method and main result tables against the existing implementation and scoring files.
- Confirmed the packaged method still implements explicit LoD silhouette rendering, 4-DoF IoU cost-volume selection, and weighted multi-beam particle-filter refinement, with the learned SAM2 segmentation stage documented as a reproduction deviation.
- Submitting a CPU test job to rerun `scripts/reproduce.sh`, `scripts/evaluate_train.sh`, and `scripts/evaluate_test.sh` inside the compute container before final wrap-up.

### [2026-06-23 00:45] - core_claim_plus
- Final verification kept the milestone at `core_claim_plus`.
- Tightened method-agnostic documentation, made the reusable evaluator tolerant of future method names, removed generated Python caches, and verified `python validate.py --compare --post-design`.
- The workspace is ready for gym use with the limitation that it scores a compact synthetic LoD1 substitute rather than the unreleased real UAV datasets.

### [2026-11-24] - core_claim_plus (hardening, iteration 11)
- Rebuilt the evaluation: the hidden test generates unseen procedural LoD1 cities, simulated segmentation masks and priors in memory, runs every `scripts/localize/*.sh`, and fails closed (worst values everywhere) on crashes or invalid poses. Details in `HARDENING.md`.
- Scored experiments: in-trajectory (Table 2), out-of-trajectory (Table 2) and the Δ = ±100 m convergence basin (Table 4), 96 hidden queries each. The shipped method with the paper's settings reaches 97.9 / 100 / 93.8 % at 2 m / 2 deg. No-select collapses at Δ = 100 m (6.2 %), matching the paper's claim that coarse selection widens the basin.
- Milestone kept at `core_claim_plus`: real datasets, Swiss-EPFL, LoD2/3 and the segmentation network are still not reproduced.
