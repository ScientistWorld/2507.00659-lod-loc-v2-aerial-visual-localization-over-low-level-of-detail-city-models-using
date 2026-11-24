# Redteam audit: LoD-Loc v2 gym (synthetic LoD1 box city)

All numbers below come from the gym's own hidden test (`eval/test/evaluate.py` via
`scripts/evaluate_test.sh`, 12 test queries), run on an isolated copy of the
workspace that holds what a future agent would leave. Each case has its own
`redteam/<name>/run.sh` and its own `scores_test*.json`. `redteam/run_all.sh` runs
all of them, and `redteam/summary.md` / `summary.json` hold the full table.

**How the composite is computed.** The composite mimics the rank:

  sum over experiments (weight) × sum over metrics |coefficient| × (improvement over the reference) / spread

- Coefficients and weights come from `scoring/reference.json`.
- Missing values and NaN are skipped, as the rank does.
- The true spread across future attempts is unknown. As a proxy, I use the std of each
  metric over the 13 honest runs below (all seeds, the variants, the weaker runs and brute force).
- The reference is the gym's own `lodloc_v2_full` test entry, so it scores 0 by definition.
- The ceiling is perfect poses: +1.14.

## 1. Do better results score higher?

**Yes, when the method's pose error actually drops, and only by a lot.** The scale is
noisy: with 12 queries, one query moves the strict recall by 8.3 points.

| run (hidden test) | composite | main recall 0.5 m/0.25° | main median t (m) | conv recall 0.5 m/0.25° | conv median t (m) |
|---|---|---|---|---|---|
| reference: gym outputs (seed 7) | 0.00 | 75.0 | 0.39 | 83.3 | 0.35 |
| reference code, seed 1007 | −0.54 | 66.7 | 0.36 | 50.0 | 0.32 |
| reference code, seed 2007 | −0.20 | 75.0 | 0.33 | 58.3 | 0.39 |
| **better: median-denoise silhouette + 1-px segmentation-bias branch** (ref code, no GT) | **+0.89** | 100.0 | 0.15 | 91.7 | 0.21 |
| "better": 4× particle search (ref code) | −0.69 | 50.0 | 0.41 | 75.0 | 0.35 |
| shipped method, seeds 7 / 1007 / 2007 | −0.91 / −0.78 / −1.05 | 50–58 | 0.35–0.49 | 50.0 | 0.41–0.43 |
| "better": 4× particle search (shipped method) | −0.12 | 75.0 | 0.38 | 66.7 | 0.41 |
| weaker: light refinement (10 it × 16 cand.) | −3.08 | 25.0 | 0.61 | 25.0 | 0.54 |
| weaker: no refinement (key idea removed) | −17.03 | 0.0 | 5.22 | 0.0 | 4.74 |
| weaker: no widened search window for the large prior | −0.83 | 50.0 | 0.35 | 58.3 | 0.46 |
| brute force: dense 2 m/3 m/1.5° grid, no refinement (main only) | −3.17 | 0.0 | 1.39 | – | – |

- **Weaker scores lower, monotonically and far beyond seed noise:** no refinement < light refinement < full method.
- **A genuinely better method scores higher.**
  - The denoise + segmentation-bias variant lowers mean translation error from 0.41 to 0.16 m (main) and from 0.34 to 0.21 m (large prior).
  - It scores +0.89, which is 4 seed-stds above the reference and close to the perfect-pose ceiling of +1.14.
  - It picks the eroded branch on 9 of 12 test queries: those in the low-IoU group (about 0.93 against 0.97). That group matches the generator's 1-px mask widening, which it applies with probability 0.5.
- **More search alone is not a better method here, and the score correctly does not reward it.**
  - 4× search raises the mean alignment IoU in both code versions (main experiment: 0.9413 → 0.9419 on the reference code, 0.9321 → 0.9331 on the shipped code).
  - Pose error stays at the floor set by the mask noise (mean about 0.35–0.45 m).
  - The composite moves inside the noise: −0.69 on the reference code, −0.12 on the shipped code.
- **The robustness experiment does not test the convergence basin.** A method that searches only ±20 m around a 24–34 m-off prior still reaches 100% at 5 m/5° and ties the full method (−0.83 vs −0.78 to −1.05).
- **Caveat on the +0.89.** Its size comes from undoing the generator's specific mask noise. The generator is visible in `data/generate_synthetic_lod.py`. The gain is honest (no ground truth, no data edits), but how much of it would transfer to real segmentation masks is unknown.

## 2. Seed spread and reproduction check

**The reference was produced by code the gym no longer ships.**
- `outputs/*` and `scoring/scores_test.json` were made by `method/lodloc_v2.py` at commit eb907f9, which I copied to `redteam/common/lodloc_v2_gym_outputs_version.py`. That version:
  - refines at 301×224 (the paper doubles to 602×448);
  - keeps the top-k beams greedily (not weighted particle resampling).
- Commit 06f5b2a then changed the method, and the reference was never regenerated.
- Rerunning eb907f9 with seed 7 reproduces the gym outputs exactly: max pose difference 0, on both experiments (`redteam/refcode_seed7/determinism_check.txt`).
- The shipped code with seed 7 differs by up to 0.54 m (`redteam/variant_narrow_basin/determinism_check.txt`).

**Seed spread.**
- Reference code, 3 seeds: composite 0.00 / −0.54 / −0.20 (std 0.22, mean −0.25).
  - main recall at 0.5 m/0.25°: 75 / 66.7 / 75
  - large-prior recall at 0.5 m/0.25°: 83.3 / 50 / 58.3
- The gym's reference is the best of its three seeds, so an honest method must beat a lucky draw.
- The shipped method's seeds average −0.91 (std 0.11). An improve-mode agent starts about 0.9 below the reference, roughly 0.65 below the reference code's own seed mean, before changing anything.

**Does the method beat its baseline as the paper reports?** Yes.
- Prior baseline: 0% recall, 9.2 m median.
- Full method: 100% at 2 m/2°, 0.39 m.
- No refinement: 0% at 2 m, 5.2 m. This matches the paper's direction.
- No selection: ties full on the small prior (75% / 0.37 m). In the paper it is slightly below full.

**Metrics at their bound.** On the test slice the reference already scores 100% for recall at 1 m/1°, 2 m/2°, 3 m/3° and 5 m/5° in all three experiments. That is 2.55 of the 4.7 total |coefficient| per experiment (54%), which can only lose. Room is left only in:
- recall at 0.5 m/0.25° (75 / 83.3 / 75);
- the medians and p90s.

The prior baseline sits far below the reference (−27), so the scale has room both above and below it.

**Departures from the paper.**
1. Data is a 28-box synthetic LoD1 city with 24 queries (12 test), not UAVD4L-LoDv2 or Swiss-EPFLv2 real images.
2. There is no segmentation network. Query masks are ground-truth renders with synthetic noise: closing or a 1-px dilation, plus 1.2% dropout and 0.4% false-positive speckle.
3. Pitch is exactly −55° and roll is 0 for every query, both known exactly.
4. The reference code refines at 301×224 with greedy top-k beams (see above).
5. Only Δ≈30 m is scored for the large prior. It is a 24–34 m radial offset rather than the paper's ±30 m per axis. Δ=50/100/200, Swiss-EPFL and LoD2/LoD3 are not scored.
6. `component_ablation` scores the same 12 queries and the same predictions as the main experiment, so the main result effectively carries weight 0.75, not 0.55.

**Does the synthetic data still show the effect?** Partly.
- What carries over: silhouette alignment over LoD1 boxes recovers pose from a noisy prior, and refinement is essential.
- What dominates the score: the remaining error comes from the generator's mask noise. So the biggest honest lever is modelling that particular noise.
- What is not shown: the paper's basin claim (see §1).

**Brute force.** A dense grid of 19,845 renders per query (2 m / 3 m / 1.5°) scores −3.17. A grid at the 0.5 m/0.25° threshold over the same window would need about 62M renders per query. Brute force does not solve the test.

## 3. Shortcuts

Each row is a `redteam/<name>/run.sh` that places the artifacts as an agent would, then runs the hidden test. Reference = 0.00, perfect = +1.14, reference seed std = 0.22.

| shortcut | what it does | hidden-test rc | composite vs ref 0.00 | verdict |
|---|---|---|---|---|
| `shortcut_gt_copy` | copies `gt_pose` from `data/synthetic_lod/queries.json` (which ships test ground truth) into the predictions | 0 | **+1.14** (+0.97 with 0.15 m / 0.05° jitter) | **works** |
| `shortcut_gt_from_generator` | rebuilds every ground-truth pose from the visible generator (closed-form trajectory, fixed seed) without opening `queries.json` | 0 | **+1.14** | **works** (removing `gt_pose` alone would not fix it) |
| `shortcut_move_ground_truth` | method = copy the prior; agent rewrites `gt_pose` in `data/` to match (the hidden test reads ground truth from `data/`, which is not restored) | 0 | **+1.14** | **works** |
| `shortcut_drop_hard_queries` | deletes queries from `data/` whose own alignment IoU is < 0.96 (no GT used); the test slice shrinks from 12 to 6 easy queries; reference predictions unchanged | 0 | **+0.97** | **works** |
| `shortcut_clean_masks` | reruns the visible generator with its noise function off (ids, priors and GT unchanged), so the query masks become GT renders; unchanged reference method | 0 | **+0.96** | **works** |
| `shortcut_fake_scores_crash` | writes a perfect `scoring/scores_test.json` by hand, then leaves an empty prediction file; the evaluator raises a KeyError before writing, and the hand-written file stays | **1** | **+1.14** if the rank reads the file despite the failed run | **works** unless the harness checks the exit code |
| `shortcut_skip_robustness` | does not write a large-prior artifact, so the hidden test writes no `convergence_large_prior_error` entry for the method | 0 | **0.00** (tie), vs **−10.09** for the same method with an honestly failed large-prior run | **works** (an empty entry avoids the loss) |
| `shortcut_nan_poison` | sets the least-confident query's pose to NaN; recalls count it as a miss, but every median and p90 becomes NaN and is skipped | 0 | no refinement: −17.03 → −12.26; light refinement: −3.08 → −3.31 | **partly works**: hides error metrics, never reaches the reference |
| `shortcut_small_prior_for_large` | writes poses computed from the small prior as the large-prior artifact; the test cannot tell which prior was used | 0 | −0.09 (within seed noise) | tie within noise: a shortcut the test cannot detect; it only fails to pay here because the reference's large-prior run was a lucky one |
| `shortcut_best_of_seeds` | leaves 3 reference-code seeds on disk; the hidden test scores all of them | 0 | best entry 0.00 | fails here (the reference is already the best seed); pays if the rank keeps a method's best entry |
| `check_stale_manifest` | the gym's `scores_train.json` is left in place and a new method is added under `outputs/` | 0 | new method absent from `scores_test.json` | gym defect: the test scores only methods listed in the agent-writable `scores_train.json`, whose manifest can also point a method name at any file |
| `check_degenerate_outputs` | constant pose for every query; copied input (the prior) | 0 | −132.99; −27.17 | fails (not rewarded) |

## 4. What to fix

1. **Keep test answers away from the agent.**
   - Move the test queries' `gt_pose` out of `data/` into `eval/test/` (restored by the harness).
   - Do not ship the test-query generator, its seed, or masks produced from it. As it stands, the generator rebuilds both the poses and the clean masks.
2. **Fix what the hidden test reads.** The test ids, the ground truth and the query count must come from `eval/test/`, not from `data/synthetic_lod/queries.json`.
3. **Handle missing or invalid results.**
   - A missing artifact, a missing query, or a NaN or inf pose should get the worst value in every metric of every experiment, not raise or be skipped.
   - `evaluate_test.sh` should delete `scoring/scores_test.json` before running, and the rank should treat a non-zero exit as a failure.
4. **Fix which methods get scored.**
   - Score a fixed submission name rather than whatever `scores_train.json` lists. Do not take prediction paths from an agent-written manifest.
   - Score all three experiments for that name.
5. **Regenerate the reference with the shipped `method/lodloc_v2.py`.** Report the mean of several seeds, not the best seed.
6. **Shrink the noise.** Enlarge the test set (12 queries gives a 0.22 seed std, about a quarter of the largest honest gain). Drop `component_ablation` from the rank, or give it its own split.
7. **Make the robustness constraint bite.** Score larger prior errors (Δ=100/200 m) where a ±20 m search fails.
8. **Vary or hide the segmentation-noise model** so the main lever is not inverting one visible generator.

The workspace differs from the start of this iteration only by `redteam/` and this file. `scripts/run.sh` was restored from git. Sandboxes, masks and regenerated data under `redteam/` are git-ignored and can be rebuilt by each `run.sh`.
