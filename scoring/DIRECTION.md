# Research Direction

## Research Problem
Aerial visual localization when the only map is a low level-of-detail (LoD1) city model: recover an accurate UAV camera pose from a query building silhouette and a noisy pose prior, without textured 3D reconstructions or high-detail geometry.

## Core Contribution
The paper shows that LoD1 building geometry alone gives accurate pose estimates and broadens the convergence basin for degraded priors. Improvements should make better use of the query evidence, the LoD1 geometry and the prior to produce more accurate 4-DoF poses, more often, from worse priors.

## Approach Scope
Valid directions include:
- more robust alignment between imperfect silhouettes and simplified LoD1 geometry (segmentation errors, missing roof detail, out-of-date maps);
- better pose search and hypothesis management, especially under large prior errors;
- more precise rendering or scoring;
- uncertainty handling;
- learned components trained on the visible training split.

Any component may be replaced if the method still localizes against the provided LoD1 model through the standard interface.

## Out of Bounds
- Richer references: textured meshes, imagery, higher-LoD models, point clouds.
- A different task (retrieval only, 2D geolocation, segmentation quality without pose).
- Test ground truth, stronger priors, or reading anything under `eval/`.
