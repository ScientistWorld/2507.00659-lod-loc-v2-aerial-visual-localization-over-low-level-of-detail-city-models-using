# Experiment Overview

All three experiments are scored on the hidden test split: 96 queries each, over two procedural LoD1 cities that a method never sees before it runs. The visible training split in `data/lodcity/train/` has the same three settings, 32 queries each. Each experiment's scored metrics are pose recalls at five position/yaw thresholds, plus median and 90th-percentile position and yaw errors. Every number is recomputed from the returned poses.

## uavd4l_lodv2_low_lod
The central claim. Can a method recover an accurate 4-DoF camera pose from a query building silhouette, a sensor-grade prior and a lightweight LoD1 city model (footprints extruded to one height, no texture, no roof detail)? The query silhouettes come from the real buildings and carry segmentation errors, so they never match the LoD1 model exactly. The question is how close to the true pose a method gets despite that mismatch.

## uavd4l_lodv2_out_of_traj
Generalization to a different flight regime: higher altitude, more oblique views and a larger prior error, over the same unseen cities. A method tuned to one viewpoint band should not lose accuracy here.

## convergence_large_prior_error
Robustness of the convergence basin. The prior's translation error is uniform in +/-100 m horizontally (+/-20 m in altitude). Accuracy is still measured at the same thresholds, so a method must both find the right place and then localize precisely. This is the constraint side of the paper's claim: precision gains on the other experiments must not come from trusting the prior more.

## Baseline rows
`prior` (the input prior returned unchanged) is computed by the evaluator. `lodloc_v2_full`, `lodloc_v2_no_refine` and `lodloc_v2_no_select` are the reference method and two incomplete versions of it, scored on every experiment.
