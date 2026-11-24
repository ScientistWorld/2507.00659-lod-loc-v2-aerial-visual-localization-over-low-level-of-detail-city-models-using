# LoD1 aerial-localization benchmark (visible training split)

`train/` holds the visible training split: two procedural LoD1 cities and three settings with 32 queries each.

| setting | queries | prior |
|---|---|---|
| `in_traj/` | altitude 70-100 m, pitch -48 to -62 deg | sensor-grade: about 6.5 m / 1.6 deg median error |
| `out_of_traj/` | altitude 100-140 m, pitch -40 to -52 deg | about 11 m / 0.9 deg median error |
| `large_prior/` | in-trajectory viewpoints | uniform +/-100 m (x, y), +/-20 m (altitude) |

Each setting directory is a complete method input:
- `setting.json`
- `queries.json`
- `scenes/` (LoD1 models)
- `masks/` (602x448 query building silhouettes; 255 = building)

See `briefing/evaluation.md` for the formats. Ground-truth poses for every training query are in `train/ground_truth.json`, outside the setting directories.

Masks are rendered from the real buildings, not from the LoD1 map:
- footprints and heights differ slightly from the map;
- some roofs are gabled or carry rooftop structures;
- a few buildings are missing from, or stale in, the map.

The masks then carry segmentation-network-like errors: boundary bias and blur, ragged edges, false-positive blobs, holes, missed buildings and speckle.

The hidden test split comes from the same generator family, on other cities, and never leaves the evaluator.
