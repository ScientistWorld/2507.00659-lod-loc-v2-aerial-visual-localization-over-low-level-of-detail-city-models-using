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
