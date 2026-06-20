# Research Direction

## Research Problem
The benchmark studies aerial visual localization when the only map reference is a low level-of-detail city model. The research question is how to recover accurate UAV camera pose from a real query image and a noisy pose prior without relying on textured 3D reconstructions or high-detail model geometry.

## Core Contribution
The paper's contribution is pose estimation from low-LoD building geometry by comparing image evidence with projected map geometry. Future improvements should stay within this low-LoD, render-and-compare localization setting and improve how visual evidence, map projection, pose search, or refinement produces accurate 4-DoF poses.

## Approach Scope
Valid work includes improving the query-side building evidence, the rendering or projection representation, the pose-hypothesis scoring function, the search/refinement strategy, robustness to noisy priors, or calibration/error handling. A scientist may replace individual components if the system still localizes against the provided LoD1 city model and is evaluated by the same pose metrics.

## Out of Bounds
- Switching the primary reference to textured meshes, satellite imagery, image retrieval databases, SfM point clouds, neural scene representations, or higher-LoD city models.
- Solving a different task, such as place retrieval without metric pose, 2D geolocation only, or semantic segmentation quality without pose evaluation.
- Using test-set ground-truth poses, manually aligned test labels, or a stronger pose prior than the benchmark supplies.
- Treating high-LoD generalization as the primary result while ignoring the LoD1 benchmark.
