# Evaluation Targets

## Primary: lod1_pose_accuracy
Tests whether the system accurately estimates UAV camera pose when the reference map is low-LoD city geometry.
- **Metric**: recall_2m_2deg, recall_3m_3deg, recall_5m_5deg (higher is better); median_translation_error_m and median_rotation_error_deg (lower is better)
- **How to run**: evaluate on the LoD1 benchmark split with real query images, priors, camera calibration, reference geometry, and ground-truth poses.

## Constraint: low_lod_reference
Checks that the central benchmark is solved using low-LoD map geometry rather than textured meshes, image databases, or higher-detail 3D reconstructions.
- **Metric**: lod_level_used (must be LoD1 for the primary benchmark); uses_texture_reference (must be false)
- **How to run**: inspect the reference asset selected by the method and record whether any textured or high-LoD reference is used for localization.

## Constraint: prior_error_robustness
Tests whether pose accuracy remains strong when the initial pose prior is degraded by larger translation errors.
- **Metric**: robust_recall_2m_2deg, robust_recall_3m_3deg, robust_recall_5m_5deg (higher is better)
- **How to run**: evaluate the same query set after applying fixed translation perturbation ranges to the prior pose.

## Secondary: high_lod_generalization
Tests whether the localization system also performs well when the reference geometry has higher LoD.
- **Metric**: recall_2m_2deg, recall_3m_3deg, recall_5m_5deg (higher is better)
- **How to run**: evaluate on available LoD2 or LoD3 benchmark variants using the same pose-error thresholds.

## Ablation: stage_contribution
Tests whether the main performance comes from the full coarse-to-fine pose estimation pipeline rather than from a single stage or the raw prior.
- **Metric**: recall_gap_to_full (lower is better for ablated variants; larger full-minus-ablated gaps indicate the full system adds value)
- **How to run**: compare the full method to configured ablations and to the prior-only baseline on the same LoD1 split.
