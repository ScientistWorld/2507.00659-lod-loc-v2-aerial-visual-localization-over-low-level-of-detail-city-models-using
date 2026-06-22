# Evaluation Targets

## Primary: uavd4l_lodv2_low_lod
Tests whether the system accurately estimates UAV camera pose when the reference map is low-LoD city geometry.
- **Metric**: recall_2m_2deg, recall_3m_3deg, recall_5m_5deg (higher is better); median_translation_error_m and median_rotation_error_deg (lower is better)
- **Constraint**: the reference must remain `data/synthetic_lod/scene.json`, a LoD1-style box city model, rather than a textured or higher-detail map.
- **How to run**: evaluate predictions for `data/synthetic_lod/queries.json` against the LoD1 box scene and query masks using `scripts/evaluate.sh`.

## Constraint: convergence_large_prior_error
Tests whether pose accuracy remains strong when the initial pose prior is degraded by larger translation errors.
- **Metric**: recall_2m_2deg, recall_3m_3deg, recall_5m_5deg (higher is better); median_translation_error_m and median_rotation_error_deg (lower is better)
- **How to run**: run the same method with `prior_pose_large`, then evaluate the resulting predictions through `scripts/evaluate.sh`.

## Ablation: component_ablation
Tests whether the main performance comes from the full coarse-to-fine pose estimation pipeline rather than from a single stage or the raw prior.
- **Metric**: recall_2m_2deg, recall_3m_3deg, recall_5m_5deg, median_translation_error_m, median_rotation_error_deg, and mean_alignment_iou
- **How to run**: compare `lodloc_v2_full`, `lodloc_v2_no_refine`, and `lodloc_v2_no_select` on the same LoD1 split using `scripts/method.sh`.
