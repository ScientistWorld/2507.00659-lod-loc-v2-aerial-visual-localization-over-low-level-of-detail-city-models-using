# Experiment Overview

## lod1_pose_accuracy
Tests the central claim: whether a system can accurately localize real aerial queries using a low-LoD city model as the reference. This experiment should report standard pose-threshold recall and median pose errors on the main LoD1 benchmark splits.

## low_lod_reference
Checks that the primary result preserves the paper's map-resource constraint. The purpose is to prevent improvements that come from using a richer reference map rather than from better localization under the low-LoD setting.

## prior_error_robustness
Tests whether the system remains accurate when the initial pose prior is made substantially noisier. This experiment measures whether the localization method has a useful convergence basin instead of depending on an already-near-correct prior.

## high_lod_generalization
Tests whether the system also works when more detailed city geometry is available. This is a secondary check of generality and should not replace the low-LoD result.

## stage_contribution
Tests whether the full localization pipeline improves over simplified variants and the prior-only baseline. The purpose is to verify that the reported performance is not explained solely by easy priors or by a single incomplete stage.
