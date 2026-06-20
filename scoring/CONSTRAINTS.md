# Scientist Constraints

## Reference Map
The primary benchmark must use the provided LoD1 city model geometry as the localization reference. Do not replace it with textured meshes, RGB render databases, satellite imagery, SfM point clouds, neural radiance fields, or LoD2/LoD3 models for the primary score. The paper's central claim is accuracy from low-detail, lightweight, privacy-preserving city geometry; richer references would sidestep that claim.

## Evaluation Data
Use the provided query images, camera metadata, pose priors, and ground-truth poses for each benchmark split. Do not add external labeled query images, additional ground-truth poses, or hand-corrected annotations for evaluation. Training or tuning data must not include test queries or their ground-truth poses.

## Problem Formulation
Report 4-DoF aerial pose accuracy under the same assumption as the paper: translation and yaw are estimated while gravity-aligned pitch and roll come from the prior/sensor metadata. Do not convert the task into image retrieval only, 2D map localization, or full 6-DoF localization with extra sensors unless those outputs are also reduced and scored by the benchmark's standard pose metrics.

## Prior Information
Methods may use the provided prior pose, but must not use a stronger prior than the benchmark supplies for the scored setting. In robustness experiments, every method must receive the same perturbation distribution and magnitude.

## Resource Scope
Do not improve scores by using a larger or more detailed reference asset than the benchmark provides. Any pretrained visual backbone or segmentation model must be declared, and it must not be trained on the benchmark test queries or their labels.

## Compliance Checklist
- [ ] Primary results use LoD1 reference geometry, not textured or higher-LoD maps.
- [ ] Evaluation uses only the benchmark query images, priors, calibration, and ground-truth poses.
- [ ] Test query poses are not used for training, tuning, retrieval database construction, or manual correction.
- [ ] Pose metrics are reported at 2m-2deg, 3m-3deg, and 5m-5deg with median translation and rotation/yaw errors where available.
- [ ] Prior-robustness runs use the same perturbation ranges for every compared method.
- [ ] Any pretrained model or external training data is declared and does not include benchmark test labels.
