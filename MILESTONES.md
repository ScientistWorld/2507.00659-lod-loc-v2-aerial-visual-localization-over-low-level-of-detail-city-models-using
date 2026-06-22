# Reproduction Milestones

**Current: secondary_claims**

## Progress Log

### [2026-06-22 23:01] - core_claim_plus
- Implemented and validated the paper's explicit silhouette-alignment localization pipeline on a deterministic LoD1 synthetic benchmark substitute.
- Reproduced the core low-LoD localization claim and added degraded-prior robustness plus component ablation experiments.
- `python validate.py --compare` passes, and the method clearly improves over the prior baseline and incomplete variants.

### [2026-06-22 23:03] - secondary_claims
- Audited the inherited workspace and confirmed the implementation is the paper's render-and-compare silhouette alignment method, not a surrogate pose regressor.
- Verified that `eval/` is method-independent and that `scripts/evaluate.sh` reads prediction artifacts rather than rerunning the method.
- Reran `scripts/evaluate.sh` successfully; the scored robustness and ablation experiments cover secondary paper claims in addition to the core low-LoD localization claim.

## Stop Justification
- Completed at milestone `secondary_claims`.
- Higher milestones would require the real UAVD4L-LoDv2 / Swiss-EPFLv2 datasets and the learned SAM2 segmentation training stage, which are not bundled with the public paper materials.
