# LoD-Loc v2 Reproduction Code

`lodloc_v2.py` implements the paper's localization pipeline on LoD1 city models:

1. read the query building silhouette (the benchmark mask; the paper predicts it with a SAM2-based network);
2. sample a 4-DoF (x, y, z, yaw) cost volume uniformly around the prior (Eq. 1; 10 m interval over the setting's prior bound), with pitch/roll fixed to the prior;
3. score each hypothesis by the IoU between the rendered LoD1 silhouette and the query silhouette at 301x224 (Eq. 2) and take the argmax;
4. refine with weighted multi-beam particle filtering at 602x448 (40 iterations, 2 beams, 52 candidates, sigma 1.5 m, 2 deg, gamma 0.3).

Variants: `--variant full | no_select | no_refine` (the paper's ablations). Queries are processed in parallel (`--workers`, default: all CPUs). Each query's random stream depends only on `--seed` and its id, so results do not depend on the worker count.

It is registered as localizers in `scripts/localize/lodloc_v2_*.sh`, which the evaluators call with a setting directory and an output directory.

The upstream release replaces the paper's OSG renderer with Blender. This reproduction uses a small CPU polygon rasterizer for LoD1 prisms.
