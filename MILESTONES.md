# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-06-22 23:01] - core_claim_plus
- Implemented and validated the paper's explicit silhouette-alignment localization pipeline on a deterministic LoD1 synthetic benchmark substitute.
- Reproduced the core low-LoD localization claim and added degraded-prior robustness plus component ablation experiments.
- `python validate.py --compare` passes, and the method clearly improves over the prior baseline and incomplete variants.

## Stop Justification
- Completed at milestone `core_claim_plus`.
- Higher milestones would require the real UAVD4L-LoDv2 / Swiss-EPFLv2 datasets and the learned SAM2 segmentation training stage, which are not bundled with the public paper materials.
