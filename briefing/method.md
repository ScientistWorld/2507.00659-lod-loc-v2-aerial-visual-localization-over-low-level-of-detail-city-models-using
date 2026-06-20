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
