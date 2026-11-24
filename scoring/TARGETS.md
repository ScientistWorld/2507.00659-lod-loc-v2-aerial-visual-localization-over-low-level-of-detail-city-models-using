# Evaluation Targets

All targets are scored on the hidden test split (96 queries per experiment, two unseen procedural LoD1 cities) by `scripts/evaluate_test.sh`, which runs every localizer in `scripts/localize/`. The visible training split (`data/lodcity/train/`, 32 queries per experiment) is scored by `scripts/evaluate_train.sh`.

## Primary: uavd4l_lodv2_low_lod (weight 0.40)
Accurate 4-DoF UAV pose from a building silhouette, a sensor-grade prior and a LoD1 city model.
- **Paper metrics** (Table 2, in-trajectory): recall at 2 m/2 deg (primary), 3 m/3 deg and 5 m/5 deg; median translation and rotation error.
- **Gym metrics**: recall at 0.5 m/0.25 deg and 1 m/1 deg; 90th-percentile translation and rotation error.
- **Constraint**: the reference geometry is the provided LoD1 model only.

## Generalization: uavd4l_lodv2_out_of_traj (weight 0.30)
The same task with out-of-trajectory viewpoints (higher, more oblique) and a larger prior error.
- **Paper metrics** (Table 2, out-of-trajectory, where the paper also reports its ablations): recall at 2 m/2 deg (primary), 3 m/3 deg and 5 m/5 deg; median errors.
- **Gym metrics**: as above.

## Constraint: convergence_large_prior_error (weight 0.30)
Accuracy must survive a degraded prior: uniform +/-100 m in x/y and +/-20 m in altitude (paper Table 4, Delta = 100 m; the altitude range is scaled).
- **Paper metrics**: recall at 2 m/2 deg (primary), 3 m/3 deg and 5 m/5 deg.
- **Gym metrics**: stricter recalls, median and 90th-percentile errors. The 90th-percentile error exposes queries that converged to the wrong place.

## Ablations
`lodloc_v2_no_refine` and `lodloc_v2_no_select` are scored on every experiment next to the full method and the prior baseline. The paper reports them for Table 2.

## Failure rule
A run that crashes, misses a query or returns a non-finite or out-of-range pose in any setting gets the worst value of every metric in every experiment.
