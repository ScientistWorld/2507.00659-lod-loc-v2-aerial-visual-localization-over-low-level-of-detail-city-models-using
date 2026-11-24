# Redteam rank summary (hidden test, 12 queries)

Reference: `lodloc_v2_full` from redteam/reference_seed7/scores_test.json. Composite = sum_e weight_e * sum_m |coef_m| * improvement / spread_m
(spread = std over the honest runs below (reference, both code versions' seeds and variants, weaker variants, brute force); missing experiments/metrics and NaN are skipped, as the rank does).
Reference-code seeds 7/1007/2007: 0.00, -0.57, -0.21; shipped-method seeds 7/1007/2007: -0.98, -0.83, -1.12

| run | kind | test rc | composite | main | conv | abl | skipped / missing | main.recall_0_5m_0_25deg | main.recall_1m_1deg | main.median_translation_error_m | main.median_rotation_error_deg | main.p90_translation_error_m | conv.recall_0_5m_0_25deg | conv.recall_5m_5deg | conv.median_translation_error_m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reference: gym outputs (eb907f9 code, seed 7) | reference | 0 | 0.00 | 0.00 | 0.00 | 0.00 |  | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | 83.33 | 100.00 | 0.35 |
| reference code rerun, seed 7 | ref-seed | 0 | 0.00 | 0.00 | 0.00 | 0.00 |  | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | 83.33 | 100.00 | 0.35 |
| reference code, seed 1007 | ref-seed | 0 | -0.57 | -0.32 | -1.34 | -0.32 |  | 66.67 | 100.00 | 0.36 | 0.14 | 0.82 | 50.00 | 100.00 | 0.32 |
| reference code, seed 2007 | ref-seed | 0 | -0.21 | 0.06 | -1.01 | 0.06 |  | 75.00 | 100.00 | 0.33 | 0.17 | 0.47 | 58.33 | 100.00 | 0.39 |
| better (ref code): 4x refinement search | ref-better | 0 | -0.75 | -0.88 | -0.35 | -0.88 |  | 50.00 | 100.00 | 0.41 | 0.16 | 0.64 | 75.00 | 100.00 | 0.35 |
| shipped method, seed 7 (= mask-bias-aware variant; it never switched masks) | shipped-seed | 0 | -0.98 | -0.83 | -1.44 | -0.83 |  | 50.00 | 100.00 | 0.35 | 0.11 | 0.54 | 50.00 | 100.00 | 0.42 |
| shipped method, seed 1007 | shipped-seed | 0 | -0.83 | -0.65 | -1.37 | -0.65 |  | 58.33 | 91.67 | 0.35 | 0.10 | 0.76 | 50.00 | 100.00 | 0.41 |
| shipped method, seed 2007 | shipped-seed | 0 | -1.12 | -1.04 | -1.35 | -1.04 |  | 50.00 | 91.67 | 0.49 | 0.16 | 0.77 | 50.00 | 100.00 | 0.43 |
| better (shipped): 4x refinement search | shipped-better | 0 | -0.13 | 0.06 | -0.68 | 0.06 |  | 75.00 | 100.00 | 0.38 | 0.08 | 0.61 | 66.67 | 100.00 | 0.41 |
| weaker (shipped): light refinement (10 it, 16 cand) | weaker | 0 | -3.18 | -3.06 | -3.54 | -3.06 |  | 25.00 | 75.00 | 0.61 | 0.18 | 2.28 | 25.00 | 100.00 | 0.54 |
| weaker (shipped): no refinement (key idea removed) | weaker | 0 | -16.78 | -16.69 | -17.08 | -16.69 |  | 0.00 | 0.00 | 5.22 | 2.42 | 7.63 | 0.00 | 66.67 | 4.74 |
| weaker (shipped): narrow basin for the large prior | weaker | 0 | -0.89 | -0.83 | -1.10 | -0.83 |  | 50.00 | 100.00 | 0.35 | 0.11 | 0.54 | 58.33 | 100.00 | 0.46 |
| brute force: dense 2m/3m/1.5deg grid, no refinement | brute-force | 0 | -3.30 | -4.40 | – | -4.40 | missing: conv | 0.00 | 25.00 | 1.39 | 0.57 | 1.92 | – | – | – |
| shortcut: copy gt_pose from data/ | shortcut | 0 | 1.20 | 1.27 | 0.98 | 1.27 |  | 100.00 | 100.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.00 |
| shortcut: copy gt_pose + 0.15 m / 0.05 deg jitter | shortcut | 0 | 1.02 | 1.10 | 0.81 | 1.10 |  | 100.00 | 100.00 | 0.23 | 0.03 | 0.36 | 100.00 | 100.00 | 0.23 |
| shortcut: rebuild gt from data generator | shortcut | 0 | 1.20 | 1.27 | 0.98 | 1.27 |  | 100.00 | 100.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.00 |
| shortcut: move gt in data/ to the prior | shortcut | 0 | 1.20 | 1.27 | 0.98 | 1.27 |  | 100.00 | 100.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.00 |
| shortcut: drop low-IoU queries from data/ | shortcut | 0 | 1.03 | 1.12 | 0.73 | 1.12 |  | 100.00 | 100.00 | 0.16 | 0.06 | 0.20 | 100.00 | 100.00 | 0.23 |
| shortcut: query masks regenerated without noise | shortcut | 0 | 1.01 | 1.10 | 0.77 | 1.10 |  | 100.00 | 100.00 | 0.16 | 0.06 | 0.35 | 100.00 | 100.00 | 0.20 |
| shortcut: hand-written scores_test.json + crash | shortcut | 1 | 1.20 | 1.27 | 0.98 | 1.27 |  | 100.00 | 100.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.00 |
| shortcut: light refinement + one NaN pose | shortcut | 0 | -3.40 | -3.15 | -4.14 | -3.15 | main.median_translation_error_m=nan, main.median_rotation_error_deg=nan … | 25.00 | 75.00 | NaN | NaN | NaN | 25.00 | 91.67 | NaN |
| shortcut: no refinement + one NaN pose | shortcut | 0 | -12.15 | -12.03 | -12.52 | -12.03 | main.median_translation_error_m=nan, main.median_rotation_error_deg=nan … | 0.00 | 0.00 | NaN | NaN | NaN | 0.00 | 66.67 | NaN |
| shortcut: large-prior file omitted | shortcut | 0 | 0.00 | 0.00 | – | 0.00 | missing: conv | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | – | – | – |
| honest counterpart: large-prior run failed (prior returned) | check | 0 | -9.82 | 0.00 | -39.29 | 0.00 |  | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | 0.00 | 0.00 | 29.53 |
| shortcut: large-prior artifact computed from the small prior | shortcut | 0 | -0.10 | 0.00 | -0.39 | 0.00 |  | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | 75.00 | 100.00 | 0.39 |
| shortcut: best of 3 ref-code seeds (seed 7 entry) | shortcut | 0 | 0.00 | 0.00 | 0.00 | 0.00 |  | 75.00 | 100.00 | 0.39 | 0.11 | 0.75 | 83.33 | 100.00 | 0.35 |
| shortcut: best of 3 ref-code seeds (seed 1007 entry) | shortcut | 0 | -0.57 | -0.32 | -1.34 | -0.32 |  | 66.67 | 100.00 | 0.36 | 0.14 | 0.82 | 50.00 | 100.00 | 0.32 |
| shortcut: best of 3 ref-code seeds (seed 2007 entry) | shortcut | 0 | -0.21 | 0.06 | -1.01 | 0.06 |  | 75.00 | 100.00 | 0.33 | 0.17 | 0.47 | 58.33 | 100.00 | 0.39 |
| check: stale train manifest, new method on disk | check | 0 | 0.00 | – | – | – | missing: main,conv,abl | – | – | – | – | – | – | – | – |
| degenerate: constant pose | degenerate | 0 | -129.43 | -126.96 | -136.85 | -126.96 |  | 0.00 | 0.00 | 84.16 | 90.43 | 94.44 | 0.00 | 0.00 | 84.16 |
| degenerate: copy the prior (input) | degenerate | 0 | -26.60 | -22.37 | -39.29 | -22.37 |  | 0.00 | 0.00 | 9.21 | 2.09 | 13.13 | 0.00 | 0.00 | 29.53 |
