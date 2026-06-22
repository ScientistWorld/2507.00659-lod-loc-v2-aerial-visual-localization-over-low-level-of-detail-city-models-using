# Experiment Overview

## uavd4l_lodv2_low_lod
Tests the central claim: whether a system can accurately localize aerial queries using a low-LoD city model as the reference. This experiment reports standard pose-threshold recall, median pose errors, and mask-alignment quality on the main LoD1 benchmark substitute.

## convergence_large_prior_error
Tests whether the system remains accurate when the initial pose prior is made substantially noisier. This experiment measures whether the localization method has a useful convergence basin instead of depending on an already-near-correct prior.

## component_ablation
Tests whether the full localization pipeline improves over simplified variants and the prior-only baseline. The purpose is to verify that the reported performance is not explained solely by easy priors or by a single incomplete stage.
