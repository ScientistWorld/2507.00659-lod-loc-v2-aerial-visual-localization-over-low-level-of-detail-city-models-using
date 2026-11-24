# Scientist Constraints

## Reference Map
Localize against the provided LoD1 city model (`scenes/*.json` in each setting). Do not build or use textured meshes, image databases, satellite imagery, point clouds, neural scene representations or higher-LoD models. The paper's claim is accuracy from low-detail, lightweight, privacy-preserving geometry.

## Inputs
A method gets only what a setting directory provides: query silhouettes, camera intrinsics, the 6-DoF prior (pitch and roll are exact; x, y, z, yaw are noisy) and the setting's published prior bound. It must not read anything under `eval/`. It must not read test inputs from any other source, use ground truth at run time, or carry information between settings beyond what its own code contains.

## Problem Formulation
Estimate the 4-DoF pose (x, y, z, yaw) with gravity-aligned pitch and roll taken from the prior, as in the paper. Report one pose per query.

## Prior Information
Use the prior each setting supplies, and no stronger one. In the degraded-prior setting every method receives the same perturbation.

## Training and Tuning
Tune only on the visible training split (`data/lodcity/train/`). Its ground truth may be used for development and for learning components. The hidden test cities are different instances of the same generator family. Any external pretrained model must be declared.

## Interface
Register a method as `scripts/localize/<name>.sh` (see `briefing/evaluation.md`). The hidden test runs it once per setting with no time limit. It must be deterministic for a fixed seed.

## Compliance Checklist
- [ ] Only the provided LoD1 geometry is used as the map.
- [ ] Only the setting's own inputs are read at run time; nothing under `eval/`.
- [ ] Every query of every setting gets a finite pose.
- [ ] No test ground truth, hand corrections or stronger priors.
