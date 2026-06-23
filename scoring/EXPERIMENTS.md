# Experiment Overview

## uavd4l_lodv2_low_lod
Tests the central claim: whether a system can accurately localize aerial queries using a low-LoD city model as the reference. This experiment reports pose-threshold recall plus median and tail pose errors on the main LoD1 benchmark substitute.
The paper's threshold recalls are retained, but the gym primary metric is median rotation error because the compact substitute can saturate the broad thresholds.

## convergence_large_prior_error
Tests whether the system remains accurate when the initial pose prior is made substantially noisier. The paper reports multiple prior-error magnitudes; this reproduction scores the `Delta=30` setting and keeps the larger perturbations as documented future expansion targets.
As in the main setting, median rotation error is the primary metric while recall thresholds remain visible comparison metrics.

## component_ablation
Tests whether the strongest submitted run improves over weaker provided variants and the prior-only baseline. The purpose is to verify that the reported performance is not explained solely by easy priors or by an incomplete localization system.

## Diagnostic Metrics
The paper reference rows contain only paper-reported threshold recalls and median pose errors. The evaluator also writes stricter threshold recalls, tail pose errors, and observation-overlap diagnostics for gym use; these diagnostics are computed from artifacts and should not be read as paper-reported numbers.
