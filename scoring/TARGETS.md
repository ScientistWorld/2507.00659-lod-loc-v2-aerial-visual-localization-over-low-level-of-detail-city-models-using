# Evaluation Targets

## Primary: uavd4l_lodv2_low_lod
Tests whether the system accurately estimates UAV camera pose when the reference map is low-LoD city geometry.
- **Paper metrics**: recall_2m_2deg, recall_3m_3deg, recall_5m_5deg (higher is better); median_translation_error_m and median_rotation_error_deg (lower is better)
- **Primary scorer**: `median_rotation_error_deg` is used as the primary comparison metric because broad paper recalls saturate on the compact synthetic substitute while the median pose-error metrics remain paper-reported and split-sensitive.
- **Gym diagnostics**: recall_0_5m_0_25deg, recall_1m_1deg, p90_translation_error_m, p90_rotation_error_deg, and observation-overlap diagnostics are computed from reproduction artifacts to reduce saturation and catch unstable methods. They are not paper-reported values.
- **Constraint**: the reference must remain `data/synthetic_lod/scene.json`, a LoD1-style box city model, rather than a textured or higher-detail map.
- **How to run**: evaluate predictions for `data/synthetic_lod/queries.json` against the provided LoD1 scene and query observations using `scripts/evaluate.sh`.

## Constraint: convergence_large_prior_error
Tests whether pose accuracy remains strong when the initial pose prior is degraded. The paper reports several perturbation magnitudes; this compact gym scores the Table 4 `Delta=30` in-trajectory setting.
- **Paper metrics**: recall_2m_2deg, recall_3m_3deg, recall_5m_5deg (higher is better); median_translation_error_m and median_rotation_error_deg (lower is better)
- **Primary scorer**: `median_rotation_error_deg` is used as the primary comparison metric for the same reason as the main target: it is paper-reported and remains informative when threshold recalls saturate.
- **Gym diagnostics**: the same stricter recalls, tail errors, and observation-overlap diagnostics are computed from artifacts but are not paper-reported values.
- **How to run**: run the same method with `prior_pose_large`, then evaluate the resulting predictions through `scripts/evaluate.sh`.

## Ablation: component_ablation
Tests whether the complete localization system improves over incomplete variants and the raw prior.
- **Paper metrics**: recall_2m_2deg, recall_3m_3deg, recall_5m_5deg, median_translation_error_m, and median_rotation_error_deg
- **Gym diagnostics**: stricter recalls, tail pose errors, and observation-overlap diagnostics are computed for scored artifacts to separate methods on the easier synthetic substitute.
- **How to run**: compare all available prediction artifacts for the same LoD1 split using `scripts/evaluate.sh`.
