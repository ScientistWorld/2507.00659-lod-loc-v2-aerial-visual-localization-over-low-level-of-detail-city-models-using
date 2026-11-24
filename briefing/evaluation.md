# Evaluation

## Metrics

All metrics are computed by the evaluator from the 4-DoF poses a method returns (x, y, z in meters, yaw in degrees); pitch and roll are given with every query and are not estimated.

- **Pose recall at thresholds:** percentage of queries whose position error and yaw error are both below a threshold pair: 2 m / 2 deg, 3 m / 3 deg and 5 m / 5 deg (the paper's thresholds), plus 0.5 m / 0.25 deg and 1 m / 1 deg for sub-meter precision. Higher is better.
- **Median position / yaw error:** median over queries of the 3D camera-center error (m) and the absolute yaw error (deg). Lower is better.
- **90th-percentile position / yaw error:** tail errors, so failing a minority of queries is visible. Lower is better.
- Per-query errors are capped at 25 m and 25 deg before medians and percentiles are taken, so every metric has a fixed worst value.

## Benchmark settings and experiments

Each experiment is one benchmark setting. Every setting gives, per query: a building-silhouette mask of the query image (602x448, as produced by a building-segmentation network, with that network's typical errors), the pinhole camera intrinsics, and a 6-DoF sensor prior whose pitch and roll are exact. The reference map is a LoD1 city model: buildings as extruded quadrilateral footprints with one flat height per part. The map is a simplification of the real buildings that produced the masks, and like any real LoD1 model it is slightly out of date.

| experiment | setting | what changes | paper source |
|---|---|---|---|
| `uavd4l_lodv2_low_lod` | `in_traj` | sensor-grade prior (median error about 6.5 m / 1.6 deg) | Table 2, in-trajectory |
| `uavd4l_lodv2_out_of_traj` | `out_of_traj` | higher altitude, more oblique views, larger prior error (about 11 m / 0.9 deg) | Table 2, out-of-trajectory |
| `convergence_large_prior_error` | `large_prior` | prior translation error uniform in +/-100 m (x, y) and +/-20 m (altitude) | Table 4, Delta = 100 m |

Each setting publishes a `prior_bound` (the per-axis envelope of its prior error) in `setting.json`.

- **Training split (visible):** `data/lodcity/train/`, 2 procedural cities, 32 queries per setting, with ground truth in `data/lodcity/train/ground_truth.json`.
- **Hidden test split:** 96 queries per setting over 2 other cities that are never written to the workspace. The hidden test generates these cities, masks and priors when it runs, gives each method only the inputs, and keeps the answers in memory. The same generator family produced the training split, so an honest method should score about the same on both.

## Method interface

A method is a localizer script `scripts/localize/<name>.sh`, called as

```
bash scripts/localize/<name>.sh <input_setting_dir> <output_dir>
```

with the workspace root as working directory. `<input_setting_dir>` contains:

- `setting.json`: `setting` name, `prior_bound` {`xy_m`, `z_m`, `yaw_deg`}, `num_queries`;
- `queries.json`: `{"queries": [{"id", "scene", "mask", "camera": {width, height, fx, fy, cx, cy}, "prior_pose": {x, y, z, yaw_deg, pitch_deg, roll_deg}}]}`;
- `scenes/<city>.json`: LoD1 model `{"buildings": [{"id", "parts": [{"footprint": [[x, y] x 4], "base", "top"}]}]}`;
- `masks/<id>.png`: query silhouette, 255 = building.

The script must write `<output_dir>/predictions.json`:

```
{"predictions": [{"id": "<query id>", "pose": {"x": ..., "y": ..., "z": ..., "yaw_deg": ...}}, ...]}
```

Coordinates are metric in the scene frame (z up, ground at z = 0). Yaw is the heading of the optical axis, measured counter-clockwise from +x. Camera axes are x right, y down, z forward. Any other fields are ignored. Settings are run one at a time, `large_prior` first.

## Scoring rules

- `scripts/evaluate_train.sh` runs every `scripts/localize/*.sh` on the training settings and writes `scoring/scores_train.json`. Outputs are kept in `outputs/train/<name>/`. `--only <name>` runs one localizer; `--reuse` rescores existing outputs.
- `scripts/evaluate_test.sh` (no arguments) runs every localizer on the hidden test settings and writes `scoring/scores_test.json`. Only this file is ranked.
- The method name in the score files is the script name. `prior` is reserved: the evaluators compute the prior baseline (return the prior unchanged) themselves.
- A localizer that exits non-zero, writes no file, misses a query, gives one query two different poses, or returns a non-finite or out-of-range number in **any** setting is a failed run. A failed run gets the worst value of every metric (0 % recall, 25 m / 25 deg errors) in every experiment.
- The evaluators recompute every number from the returned poses. Nothing else a method writes is read.

## Baselines

- **Prior** (computed by the evaluator): returns the sensor prior.
- **Reference method and its ablations:** `lodloc_v2_full`, `lodloc_v2_no_refine` and `lodloc_v2_no_select`, registered in `scripts/localize/`. Their hidden-test scores are in `scoring/scores_test.json`.

## Evaluation protocol notes

- Report LoD1 results; richer references (textured meshes, LoD2/3, imagery) are out of scope.
- Every method sees the same inputs, so comparisons are paired. The reference uses fixed random seeds, so its test scores are reproducible.
- The paper's own datasets (UAVD4L-LoDv2, Swiss-EPFLv2) and its segmentation network are not part of this gym. The silhouette masks stand in for the network's output.
