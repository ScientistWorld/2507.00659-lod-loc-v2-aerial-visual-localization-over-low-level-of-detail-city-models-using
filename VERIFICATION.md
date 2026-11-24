> **Superseded (iteration 11):** the evaluation described below was replaced. See `HARDENING.md` for the current gym: hidden in-memory test cities, the `scripts/localize/` interface, and fail-closed scoring.

# Verification Report

## Initial Assessment
The workspace started this verification at `core_claim_plus` with a working compact reproduction of the paper's accessible low-LoD pose-localization claim. The method, baseline, synthetic data, reusable evaluators, train/test split artifacts, scoring files, and prior scheduler-generated results were present. The claimed milestone is justified for the explicit localization stages on the tracked synthetic LoD1 benchmark, with the documented limitation that the real UAV datasets and learned query-preprocessing stage are not reproduced.

## Issues Found
- **Minor**: Some method-agnostic or method-safe documents used paper-specific wording for unavailable preprocessing resources and diagnostics. This could leak unnecessary implementation hints to from-scratch agents.
- **Minor**: `scripts/evaluate.sh` discovered arbitrary future method outputs but then always called the strict paper-reference comparison. Because the protected validator rejects method names absent from `reference.json`, this made the reusable evaluator brittle for future methods.
- **Minor**: Generated Python `__pycache__` directories were present after local validation.
- **Known limitation**: The packaged benchmark uses a small synthetic LoD1 substitute. The full method reaches saturated broad-threshold recall, so scoring uses stricter recalls and median/tail pose errors to preserve ranking signal.

## Fixes Applied
- Reworded `briefing/evaluation.md`, `scoring/EXPERIMENTS.md`, and `scoring/TARGETS.md` to describe the benchmark inputs, metrics, constraints, and diagnostics without naming paper-specific internal modules in method-agnostic guidance.
- Updated `scripts/evaluate.sh` so it still runs `python validate.py --compare` for known paper-reference methods, but falls back to `python validate.py --reference-only` when a future method name is present. This keeps the score writer reusable for improve-mode agents.
- Removed generated `__pycache__` directories from the working tree.
- Verified with `python validate.py --compare --post-design`; all scoring, import separation, shared-path, train/test, and paper-consistency checks passed. Shell syntax and Python compile checks also passed.

## Final Judgment
The workspace is ready to serve as a research gym for the reproduced core claim. Problem/data/eval separation is clean, `eval/` reads prediction artifacts rather than calling `method/`, train/test evaluators score the same discovered method set, and scoring rewards scientific pose-localization quantities rather than deviation from paper numbers or wall-clock speed.

- Milestone: core_claim_plus
- Ready for gym use: yes
- Confidence: medium
- Key limitation: synthetic LoD1 data only; the real UAV benchmarks and learned query-preprocessing stage remain outside this compact reproduction.
