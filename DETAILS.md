# Overview

- **Paper ID:** 2507.00659
- **Title:** LoD-Loc v2: Aerial Visual Localization over Low Level-of-Detail City Models using Explicit Silhouette Alignment
- **Domain:** Computer Vision / UAV Visual Localization
- **TL;DR:** LoD-Loc v2 estimates aerial camera pose from a query image, a noisy prior pose, and lightweight low-LoD city models by aligning building silhouettes instead of relying on textured or high-detail 3D maps.

## Short Summary

The paper targets 4-DoF UAV localization over LoD1 city models, which are far more widely available, compact, and privacy-preserving than textured meshes or higher-LoD models. Its method extracts building silhouettes from the query image, searches a 4-DoF pose cost volume around the sensor prior using silhouette IoU, and refines the selected pose with weighted multi-beam particle filtering. The authors introduce UAVD4L-LoDv2 and Swiss-EPFLv2, two LoD1 benchmark datasets covering 10.7 km^2 with real drone queries and pose annotations. Experiments report strong accuracy on LoD1 maps, improved performance on LoD2/LoD3 maps, and robustness to larger prior translation errors.

## Key Results

- On UAVD4L-LoDv2 LoD1, the full method reports 93.70 / 98.40 / 99.50% recall at 2m-2deg / 3m-3deg / 5m-5deg for in-trajectory queries and 97.90 / 99.80 / 100.00% for out-of-trajectory queries.
- On Swiss-EPFLv2 LoD1, it reports 54.20 / 74.60 / 92.00% recall for in-place queries and 31.40 / 58.53 / 86.30% for out-of-place queries.
- Under added UAVD4L-LoDv2 translation prior errors up to +/-200 m, LoD-Loc v2 remains above 90% at 2m-2deg in the reported settings, while prior LoD-Loc drops near zero.

## Packaged Reproduction Scope

The current gym scores a synthetic LoD1 substitute because the real released datasets and trained segmentation weights are unavailable here. It reproduces the explicit silhouette-alignment localization stages and keeps Swiss-EPFLv2, high-LoD generalization, and segmentation-backbone ablations as documented future extensions rather than scored claims.

---

# Problem Definition

## Research Question

Can a UAV estimate its absolute camera pose accurately using only a query image, a noisy onboard pose prior, and a lightweight georeferenced low-LoD city model? The gap is that many localization systems depend on textured reconstructions, satellite imagery, or high-LoD geometry, while widely available LoD1 city models contain only coarse building volumes and lack texture or fine structural detail.

## Why It Matters

Reliable localization from low-LoD maps would make urban UAV navigation practical in many more regions because LoD1 models are compact, broadly available, and expose less sensitive visual detail than textured maps. It also matters when GPS or other onboard priors are noisy but still provide an approximate starting pose.

## Success Criteria

A successful system returns accurate 4-DoF pose estimates, measured by recall under translation/rotation thresholds such as 2m-2deg, 3m-3deg, and 5m-5deg, plus low median translation and yaw errors. It should work on LoD1 geometry, generalize across routes or places, and remain useful when the prior pose has substantial translation error.

---

# Paper's Method

## Key Contribution

LoD-Loc v2 introduces an explicit silhouette-alignment framework for aerial localization over low-LoD city models. The core contribution is replacing the high-detail wireframe alignment used by prior LoD-Loc with building silhouette extraction, coarse pose-volume selection, and fine particle-filter refinement so the method can operate on LoD1 models.

## Approach

The problem is formulated as 4-DoF pose estimation, with translation `(x, y, z)` and yaw estimated while pitch and roll are taken from the sensor prior. The query image is passed through a SAM2-based U-like segmentation network to predict a binary building silhouette mask.

For coarse pose selection, the method uniformly samples pose hypotheses around the prior pose in `x`, `y`, `z`, and yaw. For each hypothesis, the city model is rendered into a projected building silhouette, thresholded into a mask, and scored against the query mask by intersection-over-union. The hypothesis with the highest score in the 4D cost volume becomes the coarse pose.

For fine pose estimation, LoD-Loc v2 applies particle filtering with multi-beam tracking. Candidate poses are repeatedly perturbed around current beams, rendered, scored by silhouette alignment, and resampled so the search concentrates around high-scoring regions before returning the final pose.

## Main Claims

Primary claim: explicit silhouette alignment enables accurate aerial localization over LoD1 city models, where texture-based and wireframe-based approaches are weak.

Secondary claims:
- The same framework improves localization on higher-LoD LoD2/LoD3 city models.
- The method broadens the convergence basin and tolerates larger translation errors in the prior pose.
- LoD1 city models preserve the practical advantages motivating the task: broad availability, small storage footprint, and reduced privacy exposure compared with textured 3D maps.

---

# Evaluation

## Metrics

- **Pose recall at thresholds:** percentage of queries whose translation error and yaw/rotation error are both below fixed thresholds, reported at 2m-2deg, 3m-3deg, and 5m-5deg. Higher is better.
- **Median translation error:** median Euclidean position error in meters over evaluated queries. Lower is better.
- **Median rotation/yaw error:** median orientation error in degrees over evaluated queries. Lower is better.
- **Map-detail constraint:** results should be reported for LoD1 reference geometry when evaluating the paper's central claim, not only for high-LoD or textured maps.
- **Prior-error robustness:** pose recall should be measured when the initial pose is perturbed by larger translation-error ranges. Higher recall under larger perturbations is better.

## Baselines and Targets

Reference baselines in the paper include the raw prior pose, texture-based visual localization pipelines, low-detail-map localization baselines, and the authors' previous system.

The headline LoD1 targets are the paper's full-system recalls on UAVD4L-LoDv2 and Swiss-EPFLv2. On UAVD4L-LoDv2, the reported full-system target is 93.70 / 98.40 / 99.50% for in-trajectory and 97.90 / 99.80 / 100.00% for out-of-trajectory at 2m-2deg / 3m-3deg / 5m-5deg. On Swiss-EPFLv2, the corresponding target is 54.20 / 74.60 / 92.00% for in-place and 31.40 / 58.53 / 86.30% for out-of-place.

Constraint targets should include use of LoD1 models for the central benchmark and robustness to degraded priors. The paper reports UAVD4L-LoDv2 recall remaining high for added translation prior-error ranges from +/-30 m to +/-200 m.

## Current Gym Scope

The released paper and upstream repository do not provide the real UAVD4L-LoDv2 / Swiss-EPFLv2 data files or trained query-preprocessing weights in this workspace. This reproduction therefore scores a deterministic synthetic LoD1 box-city substitute under `data/synthetic_lod/`. The scored gym covers the UAVD4L-style low-LoD localization target, a `Delta=30` degraded-prior setting, and component-level comparison runs. Swiss-EPFLv2, LoD2/LoD3 generalization, and learned query-preprocessing studies are paper context and higher-milestone targets, but they are not currently scored.

## Evaluation Protocol

The paper protocol evaluates real drone query observations with ground-truth poses and a georeferenced reference model. Report in-trajectory/in-place and out-of-trajectory/out-of-place splits separately when available, because route or place shift is part of the difficulty. Use the same camera calibration, prior-pose format, query preprocessing, and pose-error computation for every compared method.

For the central claim, evaluate against LoD1 reference geometry. High-LoD LoD2/LoD3 evaluations are secondary generalization checks and should not replace the LoD1 benchmark. For prior robustness, apply the same perturbation protocol to all methods and report threshold recall at each perturbation range.

For this packaged gym, `scripts/evaluate.sh` evaluates prediction artifacts against the synthetic substitute. Future agents should keep the same artifact format and should not use test ground-truth poses or higher-detail reference assets to improve scores.

---

# Reproduction Log

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 15m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

<!-- Write your progress here -->

</details>

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 31m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 11m | **GPU**: 0.0h
- **Jobs**: 1 total (1 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-22 22:18] - none
- Read the paper and identified LoD-Loc v2's core computation: building silhouette extraction, 4D silhouette-IoU pose cost volume, and multi-beam particle refinement.
- Verified the upstream repository exists, inspected its public release, and documented why this gym uses a compact standalone implementation.
- Prepared a synthetic LoD1 benchmark substitute with normal and degraded priors, plus scripts for baseline, method, and evaluation.

### [2026-06-22 22:21] - none
- Continuing-agent audit found the method/eval separation structurally sound and `python validate.py` passing.
- No `scoring/scores.json` exists yet, and only a partial method artifact is present, so no milestone above `none` is justified until a scheduler run completes.
- Resubmitting the compact CPU reproduction job to generate method outputs and scores.

### [2026-06-22 22:57] - core_claim_plus
- Scheduler job `4e7fd13a-591` completed successfully and ran `scripts/reproduce.sh` end to end.
- The full silhouette-alignment method achieved 100.0% recall at 2m/2deg, 3m/3deg, and 5m/5deg on the compact LoD1 benchmark, versus the prior baseline at 0.0%, 0.0%, and 8.33%.
- The degraded-prior setting also achieved 100.0% recall at all thresholds while the degraded prior baseline stayed at 0.0%.
- Component ablations ran: no-refinement dropped to 0.0% / 20.83% / 50.0% recall, while no-selection reached 95.83% at all thresholds.
- `python validate.py --compare` passes with the generated `scoring/scores.json`.

</details>

### Iteration 2: gpt-5.5
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 1 total (1 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-22 23:01] - core_claim_plus
- Implemented and validated the paper's explicit silhouette-alignment localization pipeline on a deterministic LoD1 synthetic benchmark substitute.
- Reproduced the core low-LoD localization claim and added degraded-prior robustness plus component ablation experiments.
- `python validate.py --compare` passes, and the method clearly improves over the prior baseline and incomplete variants.

### [2026-06-22 23:03] - secondary_claims
- Audited the inherited workspace and confirmed the implementation is the paper's render-and-compare silhouette alignment method, not a surrogate pose regressor.
- Verified that `eval/` is method-independent and that `scripts/evaluate.sh` reads prediction artifacts rather than rerunning the method.
- Reran `scripts/evaluate.sh` successfully; the scored robustness and ablation experiments cover secondary paper claims in addition to the core low-LoD localization claim.

</details>

### Iteration 3: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 8m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 4m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 4 total (4 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 2m | **GPU**: 0.0h
- **Jobs**: 4 total (4 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 7m | **GPU**: 0.0h
- **Jobs**: 4 total (4 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 16m | **GPU**: 0.0h
- **Jobs**: 4 total (4 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 19m | **GPU**: 0.0h
- **Jobs**: 8 total (8 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `core_claim_plus` | **Status**: error
- **Working time**: 0m | **GPU**: 0.0h
- **Jobs**: 8 total (8 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**
