# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-06-22 22:18] - none
- Read the paper and identified LoD-Loc v2's core computation: building silhouette extraction, 4D silhouette-IoU pose cost volume, and multi-beam particle refinement.
- Verified the upstream repository exists, inspected its public release, and documented why this gym uses a compact standalone implementation.
- Prepared a synthetic LoD1 benchmark substitute with normal and degraded priors, plus scripts for baseline, method, and evaluation.

### [2026-06-22 22:21] - none
- Continuing-agent audit found the method/eval separation structurally sound and `python validate.py` passing.
- No `scoring/scores.json` exists yet, and only a partial method artifact is present, so no milestone above `none` is justified until a scheduler run completes.
- Resubmitting the compact CPU reproduction job to generate method outputs and scores.

### [2026-06-22 22:57] - core_claim_plus
- Scheduler job `4e7fd13a-591` completed successfully and ran `scripts/reproduce.sh` end to end.
- The full silhouette-alignment method achieved 100.0% recall at 2m/2deg, 3m/3deg, and 5m/5deg on the compact LoD1 benchmark, versus the prior baseline at 0.0%, 0.0%, and 8.33%.
- The degraded-prior setting also achieved 100.0% recall at all thresholds while the degraded prior baseline stayed at 0.0%.
- Component ablations ran: no-refinement dropped to 0.0% / 20.83% / 50.0% recall, while no-selection reached 95.83% at all thresholds.
- `python validate.py --compare` passes with the generated `scoring/scores.json`.

### [2026-06-22 23:00] - core_claim_plus
- Fixed incorrect paper-number transcriptions in `scoring/reference.json` for the Table 2 prior and out-of-trajectory component-ablation rows.
- Re-ran `python validate.py --compare`; validation now passes under the stricter score-to-paper consistency checks.

## Stop Justification
- Stopping at `core_claim_plus`: the core explicit silhouette-alignment localization claim is reproduced on the documented synthetic LoD1 substitute, including degraded-prior and component-ablation settings. Higher milestones would require the unavailable real UAVD4L-LoDv2 / Swiss-EPFLv2 benchmark data and learned SAM2 segmentation training pipeline.
