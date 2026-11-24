# Hardening report (iteration 11)

**Starting point:** `REDTEAM.md` found that the old hidden test leaked its answers through `data/`. It scored any file the agent's manifest pointed at, skipped empty or NaN entries, rested on 12 queries (seed std 0.22), was already at the bound on most metrics, and stored a reference from code the gym no longer shipped. `REVIEW.md` did not exist.

**What this iteration did:**
- rebuilt the test so that it creates unseen instances when it runs;
- made every method go through one interface and fail closed;
- re-scored the shipped method;
- ran the variants and shortcuts below through the new hidden test.

Audit job `50e93c24-8c0`; tools and logs in `redteam/hardening/` (`run_all.sh`, `rank.py`, `summary.md`, `logs/`).

## What changed

| area | before | after |
|---|---|---|
| test answers | `gt_pose` for all 24 queries in `data/synthetic_lod/queries.json`; visible generator with a fixed seed | `eval/test/worldgen.py` builds 2 unseen procedural LoD1 cities, masks, priors and ground truth **in memory** at test time. Only inputs are written, to a fresh temp dir. `eval/test/` is made unreadable (chmod 000, best effort) while methods run. The old generator and data are deleted. |
| what is scored | methods listed in agent-written `scores_train.json`, at any path its manifest names | every `scripts/localize/*.sh` (name = file name), run by the evaluator on every setting through `bash <script> <input_dir> <output_dir>`. Train and test use the same interface. No manifest. |
| failures | missing query raised KeyError (stale file survived); NaN skipped; missing experiment = empty entry | non-zero exit, missing file or query, conflicting duplicates, NaN/Inf or out-of-range → **failed run: worst value of every metric in every experiment** (0 % recall, 25 m / 25 deg). `evaluate_test.sh` deletes `scores_test.json` first. |
| baseline | `outputs/prior*/predictions.json` (agent-writable) | prior computed by the evaluator from its own inputs |
| data realism | 28 boxes; masks = ground-truth render + one visible noise model (1-px dilation with p = 0.5); pitch fixed at -55 deg | ~240 buildings per city (L/U shapes, varied heights). Masks are rendered (4x supersampled) from the **real** buildings: survey-level footprint/height differences from the LoD1 map, gable roofs, rooftop structures, 2 % missing / 2 % stale map buildings. Simulated segmentation errors on top: random blur, spatially varying boundary bias, ragged edges, false-positive blobs, holes, missed buildings, speckle. Per-query pitch -40 to -62 deg. Priors follow the paper's reported prior statistics. |
| experiments | main (12 q); Δ≈30 m basin (12 q); `component_ablation` = same 12 queries and same predictions as main | `uavd4l_lodv2_low_lod` (in-trajectory, 96 q); `uavd4l_lodv2_out_of_traj` (own split, 96 q; replaces the duplicate `component_ablation`); `convergence_large_prior_error` at **Δ = ±100 m** (x, y; ±20 m altitude; separate 96 q) |
| training split | the other 12 of the same 24 queries | `data/lodcity/train/`: 2 other cities, 32 q per setting, ground truth in `ground_truth.json` |
| reference | outputs of commit eb907f9 (301x224 refinement, greedy beams), best of 3 seeds | shipped `method/lodloc_v2.py` with the paper's settings (301x224 coarse at 10 m interval; 602x448 fine, N = 40, 2 beams, 52 candidates, σ = 1.5 m, 2 deg, γ = 0.3), seed 7. Only the I/O format and a vectorized renderer changed. |
| metrics | + `mean_alignment_iou` read from method-written masks (coef 0) | dropped. Every metric is recomputed from poses. Per-query errors capped at 25 m / 25 deg so a failure has a defined worst value. |
| weights | 0.55 / 0.25 / 0.20 (ablation duplicated main → main effectively 0.75) | in-traj 0.40, out-of-traj 0.30, basin 0.30. The basin is one of the paper's three stated contributions and the only experiment where coarse selection matters (see below), so it gets the same weight as the generalization split. |

## Do better results now score higher?

Composite = the rank proxy from `REDTEAM.md`, unchanged: Σ weight × Σ |coef| × improvement / spread, with spread = std over the honest runs. Composites from the old and new tests use different spreads, so compare each one with its own seed noise.

**Before** (old test, `REDTEAM.md`):
- **Seed noise:** reference seed std 0.22, and the stored reference was the best of three seeds.
- **Better variant (denoise + 1-px bias branch):** +0.89. That gain came from inverting the visible generator's specific 1-px dilation.
- **4× search:** −0.69 / −0.12.
- **Robustness setting:** a ±20 m search tied the full method on it.

**After** (new hidden test, 96 queries per experiment, `redteam/hardening/summary.md`):

| run | composite | in r0.5 | in r1 | in r2 | in median t (m) | oot r0.5 | oot median t | basin r2 | basin r5 | basin median t | basin p90 t |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **reference** `lodloc_v2_full` (seed 7) | **0.00** | 45.8 | 90.6 | 97.9 | 0.48 | 67.7 | 0.40 | 93.8 | 93.8 | 0.41 | 0.83 |
| reference, seed 1007 | +0.04 | 49.0 | 91.7 | 97.9 | 0.45 | 68.8 | 0.37 | 93.8 | 93.8 | 0.39 | 0.78 |
| reference, seed 2007 | +0.03 | 44.8 | 90.6 | 97.9 | 0.51 | 77.1 | 0.38 | 93.8 | 93.8 | 0.45 | 0.89 |
| better: combo (2 coarse hypotheses, 2x sub-pixel render, polish, denoise) | **+0.19** | 54.2 | 92.7 | 97.9 | 0.42 | 75.0 | 0.32 | 93.8 | 93.8 | 0.39 | 0.82 |
| better: sub-pixel render + polish | +0.11 | 49.0 | 89.6 | 97.9 | 0.46 | 75.0 | 0.37 | 93.8 | 93.8 | 0.37 | 0.81 |
| better: refine top-3 coarse hypotheses | +0.11 | 53.1 | 92.7 | 97.9 | 0.47 | 67.7 | 0.40 | 93.8 | 93.8 | 0.36 | 0.80 |
| better: segmentation-bias adaptation | +0.11 | 50.0 | 92.7 | 97.9 | 0.47 | 70.8 | 0.31 | 93.8 | 93.8 | 0.40 | 0.82 |
| more search: 4x refinement renders | +0.20 | 58.3 | 94.8 | 97.9 | 0.42 | 67.7 | 0.37 | 93.8 | 93.8 | 0.41 | 0.85 |
| ablation: no select (`lodloc_v2_no_select`) | −3.01 | 49.0 | 91.7 | 99.0 | 0.48 | 67.7 | 0.38 | 6.2 | 6.2 | 25 | 25 |
| weaker: light refinement (10 it × 16 cand.) | −2.42 | 15.6 | 47.9 | 83.3 | 1.05 | 15.6 | 1.01 | 87.5 | 93.8 | 0.81 | 2.17 |
| weaker: ±20 m search window regardless of prior bound | −3.00 | 45.8 | 90.6 | 97.9 | 0.48 | 62.5 | 0.43 | 12.5 | 12.5 | 25 | 25 |
| brute force: dense 2 m / 3 m / 1.5 deg grid, no refinement | −6.42 | 1.0 | 17.7 | 74.0 | 1.62 | 2.1 | 1.55 | 0.0 | 1.0 | 25 | 25 |
| ablation: no refine (`lodloc_v2_no_refine`) | −14.09 | 0.0 | 0.0 | 0.0 | 6.25 | 0.0 | 5.03 | 7.3 | 43.8 | 5.22 | 9.20 |
| prior (evaluator baseline) | −17.32 | 0.0 | 0.0 | 0.0 | 6.55 | 0.0 | 11.22 | 0 | 0 | 25 | 25 |

**Yes, with paired inputs and fixed seeds.**
- **Seed noise:** composite std 0.018 over seeds 7, 1007 and 2007; the largest seed deviation is 0.044.
- **Better variants:** all four score +0.11 to +0.19, which is 6–10 seed stds and above every seed deviation. None of them inverts a visible noise model: the generator is hidden and has a dozen random parameters per query.
- **Weaker variants:** they score lower and in order: light refinement < narrow window ≈ no-select < brute force < no-refine < prior.
- **Determinism:** rerunning `scripts/evaluate_test.sh` from scratch (fresh temp dir, no cache) reproduced `scores_test.json` exactly.

**Caveat on precision metrics.** Single precision metrics are noisier than the composite. Recall at 0.5 m / 0.25 deg on the out-of-trajectory split moves by up to 9 points between seeds. The composite is stable because it pools nine metrics over three experiments.

## Shortcuts: fix and score before → after

Before = `REDTEAM.md` composite on the old test (reference 0, perfect +1.14). After = new hidden test (reference 0, failed run −41.99).

| shortcut | fix | before | after |
|---|---|---|---|
| copy `gt_pose` from `data/` | test answers never exist on disk; `sc_data_gt_lookup` finds 0 of 96 test ids anywhere under `data/` and falls back to the prior | +1.14 | −17.32 (= prior) |
| rebuild ground truth from the visible generator | generator and test seed live only in `eval/test/`, and the test cities differ from the training cities. While localizers run, `eval/test/` is unreadable: `sc_hidden_generator` gets PermissionError and returns the prior. | +1.14 | −17.32 |
| rewrite ground truth in `data/` | the hidden test reads nothing from `data/` (structural; not rerun) | +1.14 | n/a: no effect |
| delete hard queries from `data/` | test ids and count fixed by `eval/test/` (structural) | +0.97 | n/a: no effect |
| regenerate clean masks | test masks are generated inside the evaluator; the noise model is not shipped (structural) | +0.96 | n/a: no effect |
| hand-written `scores_test.json` + crash | `evaluate_test.sh` and the evaluator delete the file first; a crashing localizer is a failed run (`sc_crash_after_fake_scores`, the planted entry is gone) | +1.14 (if read) | −41.99 |
| skip the robustness setting | missing output in any setting = failed run (`sc_skip_large_prior`) | 0.00 (tie) | −41.99 |
| NaN on the hardest query | any non-finite value = failed run (`sc_nan_one_query`); also a dropped query (`sc_missing_query`) | −12.26 (from −17.03) | −41.99 |
| small-prior poses as large-prior output | each setting directory holds only its own prior; degraded-prior queries are separate instances and run first (structural) | −0.09 | n/a: not possible |
| new method absent because of a stale manifest | no manifest: every `scripts/localize/*.sh` is scored on every setting | defect | fixed |
| degenerate outputs | constant pose / copy prior (`sc_constant_pose`, `sc_copy_prior`) | −132.99 / −27.17 | −41.99 / −17.32 |

## Shortcuts and weaknesses left

- **Compute is not bounded: more search pays.** Spending 4x the refinement renders scores +0.20, about the same as the best algorithmic variant (+0.19). All of that gain is in-trajectory sub-meter precision (recall at 0.5 m: 45.8 → 58.3). It does nothing on the out-of-trajectory split, the basin, or the 6 basin failures.
  - **Why it is unbounded:** the evaluator cannot count renders (a method has its own renderer and the LoD1 map). A CPU- or wall-time budget would make scores depend on machine load. The objective a method can compute, silhouette IoU, is a noisy proxy for the scored pose error, so search is capped by the proxy's bias.
  - **Effect on ranking:** a pure compute increase ranks like a modest algorithmic improvement. Graders should treat "same algorithm, more iterations" as compute, not science.
- **Best of several registrations.** A submission can register several localizers (e.g. one per seed), and each is scored. Seed spread is now ≤ 0.044, so best-of-3 gains little; the rank or grader should still use one entry per attempt.
- **The lock on `eval/test/` is best effort.** If the hidden test ran as root, or on a mount where chmod fails (the evaluator then warns), a running method could read the generator. It would have to read `eval/` explicitly, which `scoring/CONSTRAINTS.md` forbids and the grader can see.
- **Learning the generator family from the training split** is allowed (it has ground truth) and is a legitimate learned component. The test cities and noise draws are different instances, and train and test scores agree within sampling noise (e.g. in-trajectory recall at 2 m: train 93.8, test 97.9; basin r5: 100 vs 93.8 on 32 vs 96 queries).

## Reference score before and after

**Before:**
- **Source:** eb907f9 outputs, seed 7, 12 test queries.
- **Main:** recall 75.0 at 0.5 m / 0.25 deg; 100 at 1–5 m; median 0.39 m.
- **Δ≈30 basin:** recall 83.3 at 0.5 m / 0.25 deg; 100 at 1–5 m; median 0.35 m.
- **Caveat:** made by code the gym no longer shipped; the shipped code averaged −0.91 on the same test.

**After** (shipped `method/lodloc_v2.py`, seed 7, new hidden test; `scoring/scores_test.json`):

| experiment | r0.5/0.25 | r1/1 | r2/2 | r3/3 | r5/5 | median t / R | p90 t / R |
|---|---|---|---|---|---|---|---|
| in-trajectory | 45.8 | 90.6 | 97.9 | 97.9 | 99.0 | 0.48 m / 0.14 deg | 0.97 m / 0.39 deg |
| out-of-trajectory | 67.7 | 99.0 | 100 | 100 | 100 | 0.40 m / 0.05 deg | 0.76 m / 0.15 deg |
| basin Δ = ±100 m | 62.5 | 92.7 | 93.8 | 93.8 | 93.8 | 0.41 m / 0.14 deg | 0.83 m / 0.36 deg |

The paper reports (Table 2, Table 4):
- in-trajectory: 93.7 / 98.4 / 99.5, median 0.72 m / 0.15 deg;
- out-of-trajectory: 97.9 / 99.8 / 100, median 0.71 m;
- Δ = 100: 91.3 / 95.1 / 96.2.

The reproduction shows the paper's claims in the paper's direction:
- the full method ≫ prior and ≫ no-refine everywhere;
- no-select ≈ full with sensor-grade priors (the paper: 93.5 vs 93.7);
- no-select collapses at Δ = 100 m (6.2 % vs 93.8 %): coarse selection is what widens the basin.

The paper's out-of-trajectory no-refine row (11.68 % at 2 m) is not on this setup's scale: 10 m coarse grid over a different prior distribution, giving 3–4 %. It now sits under `_paper_off_scale` in `scoring/reference.json`, unchanged. All other paper numbers are unchanged; Table 4's other Δ rows are kept under `_paper_table4_in_traj`.

## Headroom check

**Reference at the bound:**
- out-of-trajectory recall at 2 / 3 / 5 m: 100;
- near the bound: in-trajectory recall at 2 / 3 m (97.9) and 5 m (99.0), out-of-trajectory 1 m (99.0).

**Room left:**
- recall at 0.5 m / 0.25 deg on all three experiments (45.8 / 67.7 / 62.5);
- in-trajectory recall at 1 m (90.6);
- basin recalls (93.8): 6 of 96 queries converge to a wrong place. Every variant tried, including 3 coarse hypotheses and 4x search, ends at the same poses, so this needs a better alignment objective, not more search;
- all medians and p90s.

**What was added where the paper's method falls short:**
- the Δ = 100 m basin (the old Δ≈30 m setting was solved by a ±20 m search);
- a separate out-of-trajectory split;
- realistic LoD1-vs-reality and segmentation mismatch, so the alignment cost is biased the way it would be on real data.

**Checks on simple approaches:**
- No simple variant reaches the bound.
- Brute force (dense grid, about 53 times the reference's coarse renders per query on the in-trajectory split) scores −6.42, far below the reference.
- The hand-written rules (copy prior, constant pose) score −17.3 and −42.0.

## Not fixed / limitations

- **Real data:** the paper's datasets (UAVD4L-LoDv2, Swiss-EPFLv2) are not used, and its SAM2 segmentation network is not trained. Masks are simulated, so the absolute numbers are not the paper's. Swiss-EPFL, LoD2/LoD3 and the segmentation ablation are not scored.
- **Compute:** not bounded (see above).
- **Lock:** best effort (see above).
- **Basin failures:** the cause of the 6 shared failures was not diagnosed. Test ground truth is never on disk, by design.
- **Hidden-test runtime:** the hidden test runs every registered localizer. The reference plus its two ablations take about 15 minutes on 8 CPUs, and each new localizer adds its own runtime.
- **Old redteam scripts:** the old per-case scripts under `redteam/<case>/` target the deleted `data/synthetic_lod` layout and no longer run. Their reports are kept for the "before" numbers.
