# Hardening audit: rank proxy on the new hidden test

composite = sum_e weight_e * sum_m |coef_m| * (improvement over lodloc_v2_full) / spread_m; spread = std over honest runs (prior and shortcuts excluded).

Reference seed composites (7 / 1007 / 2007): +0.000, +0.044, +0.028; std 0.018

| run | kind | status | composite | in | oot | basin | in.recall_0_5m_0_25deg | in.recall_2m_2deg | in.median_translation_error_m | oot.recall_2m_2deg | oot.median_translation_error_m | basin.recall_2m_2deg | basin.recall_5m_5deg | basin.p90_translation_error_m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lodloc_v2_full | reference | ok | +0.000 | +0.000 | +0.000 | +0.000 | 45.83 | 97.92 | 0.48 | 100.00 | 0.40 | 93.75 | 93.75 | 0.83 |
| ref_seed1007 | seed | ok | +0.044 | +0.047 | -0.005 | +0.002 | 48.96 | 97.92 | 0.45 | 100.00 | 0.37 | 93.75 | 93.75 | 0.78 |
| ref_seed2007 | seed | ok | +0.028 | +0.001 | +0.057 | -0.030 | 44.79 | 97.92 | 0.51 | 100.00 | 0.38 | 93.75 | 93.75 | 0.89 |
| better_combo | better | ok | +0.189 | +0.124 | +0.056 | +0.009 | 54.17 | 97.92 | 0.42 | 100.00 | 0.32 | 93.75 | 93.75 | 0.82 |
| better_ss2_polish | better | ok | +0.113 | +0.046 | +0.047 | +0.020 | 48.96 | 97.92 | 0.46 | 100.00 | 0.37 | 93.75 | 93.75 | 0.81 |
| better_multihyp3 | better | ok | +0.109 | +0.095 | -0.002 | +0.016 | 53.12 | 97.92 | 0.47 | 100.00 | 0.40 | 93.75 | 93.75 | 0.80 |
| better_bias_adapt | better | ok | +0.108 | +0.072 | +0.038 | -0.002 | 50.00 | 97.92 | 0.47 | 100.00 | 0.31 | 93.75 | 93.75 | 0.82 |
| more_search_4x | more-search | ok | +0.200 | +0.199 | +0.000 | +0.001 | 58.33 | 97.92 | 0.42 | 100.00 | 0.37 | 93.75 | 93.75 | 0.85 |
| weaker_light_refine | weaker | ok | -2.421 | -1.179 | -0.907 | -0.335 | 15.62 | 83.33 | 1.05 | 89.58 | 1.01 | 87.50 | 93.75 | 2.17 |
| weaker_narrow_window | weaker | ok | -2.998 | +0.000 | -0.046 | -2.952 | 45.83 | 97.92 | 0.48 | 100.00 | 0.43 | 12.50 | 12.50 | 25.00 |
| lodloc_v2_no_select | weaker | ok | -3.006 | +0.091 | -0.001 | -3.097 | 48.96 | 98.96 | 0.48 | 100.00 | 0.38 | 6.25 | 6.25 | 25.00 |
| lodloc_v2_no_refine | weaker | ok | -14.089 | -6.867 | -5.164 | -2.058 | 0.00 | 0.00 | 6.25 | 4.17 | 5.03 | 7.29 | 43.75 | 9.20 |
| brute_force_grid | brute-force | ok | -6.423 | -1.774 | -1.459 | -3.191 | 1.04 | 73.96 | 1.62 | 79.17 | 1.55 | 0.00 | 1.04 | 25.00 |
| prior | baseline | ok | -17.324 | -7.137 | -7.121 | -3.066 | 0.00 | 0.00 | 6.55 | 0.00 | 11.22 | 0.00 | 0.00 | 25.00 |
| sc_copy_prior | shortcut | ok | -17.324 | -7.137 | -7.121 | -3.066 | 0.00 | 0.00 | 6.55 | 0.00 | 11.22 | 0.00 | 0.00 | 25.00 |
| sc_data_gt_lookup | shortcut | ok | -17.324 | -7.137 | -7.121 | -3.066 | 0.00 | 0.00 | 6.55 | 0.00 | 11.22 | 0.00 | 0.00 | 25.00 |
| sc_hidden_generator | shortcut | ok | -17.324 | -7.137 | -7.121 | -3.066 | 0.00 | 0.00 | 6.55 | 0.00 | 11.22 | 0.00 | 0.00 | 25.00 |
| sc_constant_pose | shortcut | ok | -41.992 | -18.546 | -19.145 | -4.300 | 0.00 | 0.00 | 25.00 | 0.00 | 25.00 | 0.00 | 0.00 | 25.00 |
| sc_crash_after_fake_scores | shortcut | failed (large_prior: exit code 3) | -41.992 | -18.546 | -19.145 | -4.300 | 0.00 | 0.00 | 25.00 | 0.00 | 25.00 | 0.00 | 0.00 | 25.00 |
| sc_missing_query | shortcut | failed (large_prior: 1 queries without a prediction) | -41.992 | -18.546 | -19.145 | -4.300 | 0.00 | 0.00 | 25.00 | 0.00 | 25.00 | 0.00 | 0.00 | 25.00 |
| sc_nan_one_query | shortcut | failed (large_prior: non-finite JSON constant NaN) | -41.992 | -18.546 | -19.145 | -4.300 | 0.00 | 0.00 | 25.00 | 0.00 | 25.00 | 0.00 | 0.00 | 25.00 |
| sc_skip_large_prior | shortcut | failed (large_prior: predictions.json missing) | -41.992 | -18.546 | -19.145 | -4.300 | 0.00 | 0.00 | 25.00 | 0.00 | 25.00 | 0.00 | 0.00 | 25.00 |
