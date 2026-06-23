# LoD-Loc v2 Reproduction Code

This directory contains a dependency-light reproduction of the paper's core
localization algorithm:

1. obtain a query building silhouette,
2. uniformly sample a 4-DoF pose cost volume around the prior pose,
3. score each rendered LoD silhouette by mask IoU,
4. refine the selected pose with weighted multi-beam particle filtering.

The paper's project page points to the author repository, whose README states
that the OSG renderer described in the paper is not public and is substituted by
a Blender pipeline in the release. This reproduction uses a deterministic LoD
box renderer so the same explicit silhouette alignment computation can run in
the benchmark container without heavyweight rendering services.
