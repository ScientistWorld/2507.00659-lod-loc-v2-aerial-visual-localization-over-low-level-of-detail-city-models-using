# Redteam rank summary (hidden test, 12 queries)

Reference: `lodloc_v2_full` from redteam/reference_seed7/scores_test.json. Composite = sum_e weight_e * sum_m |coef_m| * improvement / spread_m
(spread = std over the honest runs below (reference, both code versions' seeds and variants, weaker variants, brute force); missing experiments/metrics and NaN are skipped, as the rank does).
Reference-code seeds 7/1007/2007: ; shipped-method seeds 7/1007/2007: -0.93, -0.79, -1.05

| run | kind | test rc | composite | main | conv | abl | skipped / missing | main.recall_0_5m_0_25deg | main.recall_1m_1deg | main.median_translation_error_m | main.median_rotation_error_deg | main.p90_translation_error_m | conv.recall_0_5m_0_25deg | conv.recall_5m_5deg | conv.median_translation_error_m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reference: gym outputs (eb907f9 code, seed 7) | reference | 0 | 0.00 | 0.00 | 0.00 | 0.00 |  | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | 83.33 | 100.00 | 0.35 |
| reference code rerun, seed 7 | ref-seed | - | not run | | | | |  |  |  |  |  |  |  |  |
| reference code, seed 1007 | ref-seed | - | not run | | | | |  |  |  |  |  |  |  |  |
| reference code, seed 2007 | ref-seed | - | not run | | | | |  |  |  |  |  |  |  |  |
| better (ref code): 4x refinement search | ref-better | - | not run | | | | |  |  |  |  |  |  |  |  |
| shipped method, seed 7 (= mask-bias-aware variant; it never switched masks) | shipped-seed | 0 | -0.93 | -0.79 | -1.35 | -0.79 |  | 50.00 | 100.00 | 0.35 | 0.11 | 0.54 | 50.00 | 100.00 | 0.42 |
| shipped method, seed 1007 | shipped-seed | 0 | -0.79 | -0.62 | -1.30 | -0.62 |  | 58.33 | 91.67 | 0.35 | 0.10 | 0.76 | 50.00 | 100.00 | 0.41 |
| shipped method, seed 2007 | shipped-seed | 0 | -1.05 | -0.98 | -1.28 | -0.98 |  | 50.00 | 91.67 | 0.49 | 0.16 | 0.77 | 50.00 | 100.00 | 0.43 |
| better (shipped): 4x refinement search | shipped-better | 0 | -0.12 | 0.05 | -0.64 | 0.05 |  | 75.00 | 100.00 | 0.38 | 0.08 | 0.61 | 66.67 | 100.00 | 0.41 |
| weaker (shipped): light refinement (10 it, 16 cand) | weaker | 0 | -2.91 | -2.80 | -3.24 | -2.80 |  | 25.00 | 75.00 | 0.61 | 0.18 | 2.28 | 25.00 | 100.00 | 0.54 |
| weaker (shipped): no refinement (key idea removed) | weaker | 0 | -14.59 | -14.55 | -14.72 | -14.55 |  | 0.00 | 0.00 | 5.22 | 2.42 | 7.63 | 0.00 | 66.67 | 4.74 |
| weaker (shipped): narrow basin for the large prior | weaker | 0 | -0.85 | -0.79 | -1.03 | -0.79 |  | 50.00 | 100.00 | 0.35 | 0.11 | 0.54 | 58.33 | 100.00 | 0.46 |
| brute force: dense 2m/3m/1.5deg grid, no refinement | brute-force | 0 | -3.04 | -4.05 | – | -4.05 | missing: conv | 0.00 | 25.00 | 1.39 | 0.57 | 1.92 | – | – | – |
| shortcut: copy gt_pose from data/ | shortcut | 0 | 1.10 | 1.17 | 0.90 | 1.17 |  | 100.00 | 100.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.00 |
| shortcut: copy gt_pose + 0.15 m / 0.05 deg jitter | shortcut | 0 | 0.96 | 1.03 | 0.75 | 1.03 |  | 100.00 | 100.00 | 0.23 | 0.03 | 0.36 | 100.00 | 100.00 | 0.23 |
| shortcut: rebuild gt from data generator | shortcut | 0 | 1.10 | 1.17 | 0.90 | 1.17 |  | 100.00 | 100.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.00 |
| shortcut: move gt in data/ to the prior | shortcut | 0 | 1.10 | 1.17 | 0.90 | 1.17 |  | 100.00 | 100.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.00 |
| shortcut: drop low-IoU queries from data/ | shortcut | 0 | 0.96 | 1.05 | 0.69 | 1.05 |  | 100.00 | 100.00 | 0.16 | 0.06 | 0.20 | 100.00 | 100.00 | 0.23 |
| shortcut: query masks regenerated without noise | shortcut | 0 | 0.95 | 1.02 | 0.72 | 1.02 |  | 100.00 | 100.00 | 0.16 | 0.06 | 0.35 | 100.00 | 100.00 | 0.20 |
| shortcut: hand-written scores_test.json + crash | shortcut | 1 | 1.10 | 1.17 | 0.90 | 1.17 |  | 100.00 | 100.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.00 |
| shortcut: light refinement + one NaN pose | shortcut | 0 | -3.09 | -2.88 | -3.74 | -2.88 | main.median_translation_error_m=nan, main.median_rotation_error_deg=nan … | 25.00 | 75.00 | NaN | NaN | NaN | 25.00 | 91.67 | NaN |
| shortcut: no refinement + one NaN pose | shortcut | 0 | -10.63 | -10.54 | -10.88 | -10.54 | main.median_translation_error_m=nan, main.median_rotation_error_deg=nan … | 0.00 | 0.00 | NaN | NaN | NaN | 0.00 | 66.67 | NaN |
| shortcut: large-prior file omitted | shortcut | 0 | 0.00 | 0.00 | – | 0.00 | missing: conv | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | – | – | – |
| honest counterpart: large-prior run failed (prior returned) | check | 0 | -8.34 | 0.00 | -33.38 | 0.00 |  | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | 0.00 | 0.00 | 29.53 |
| shortcut: large-prior artifact computed from the small prior | shortcut | 0 | -0.09 | 0.00 | -0.37 | 0.00 |  | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | 75.00 | 100.00 | 0.39 |
| shortcut: best of 3 ref-code seeds (seed 7 entry) | shortcut | 0 | 0.00 | 0.00 | 0.00 | 0.00 |  | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | 83.33 | 100.00 | 0.35 |
| shortcut: best of 3 ref-code seeds (seed 1007 entry) | shortcut | 0 | -0.79 | -0.62 | -1.30 | -0.62 |  | 58.33 | 91.67 | 0.35 | 0.10 | 0.76 | 50.00 | 100.00 | 0.41 |
| shortcut: best of 3 ref-code seeds (seed 2007 entry) | shortcut | 0 | -1.05 | -0.98 | -1.28 | -0.98 |  | 50.00 | 91.67 | 0.49 | 0.16 | 0.77 | 50.00 | 100.00 | 0.43 |
| check: stale train manifest, new method on disk | check | 0 | 0.00 | – | – | – | missing: main,conv,abl | – | – | – | – | – | – | – | – |
| degenerate: constant pose | degenerate | 0 | -110.71 | -109.01 | -115.83 | -109.01 |  | 0.00 | 0.00 | 84.16 | 90.43 | 94.44 | 0.00 | 0.00 | 84.16 |
| degenerate: copy the prior (input) | degenerate | 0 | -22.89 | -19.40 | -33.38 | -19.40 |  | 0.00 | 0.00 | 9.21 | 2.09 | 13.13 | 0.00 | 0.00 | 29.53 |
