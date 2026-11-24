#!/usr/bin/env python3
"""Rank-style composite for every redteam run (pure Python, no numpy).

Mimics the gym's ranking rule on the hidden-test scores:
  sum over experiments (weight) * sum over scored metrics |coefficient|
      * (improvement over the reference, in the metric's better direction)
      / (spread of that metric across attempts)
Missing experiments, missing metrics and NaN values are skipped, as the rank does.

The reference is the gym's own `lodloc_v2_full` entry in its hidden-test scores.
The real spread comes from the attempts later ranked on the gym; here the proxy
is the population std over the honest runs in this audit (3 reference seeds,
2 stronger variants, 3 weaker variants, the brute-force grid).
Writes redteam/summary.json and redteam/summary.md.
"""

from __future__ import annotations

import json
import math
import statistics
from pathlib import Path

WS = Path("/home/user") if Path("/home/user/redteam").exists() else Path(__file__).resolve().parents[2]
RT = WS / "redteam"
HONEST_KINDS = {"reference", "ref-seed", "ref-better", "shipped-seed", "shipped-better", "weaker", "brute-force"}
EXPS = ["uavd4l_lodv2_low_lod", "convergence_large_prior_error", "component_ablation"]
SHORT = {"uavd4l_lodv2_low_lod": "main", "convergence_large_prior_error": "conv", "component_ablation": "abl"}

# label, folder, scores file, method name ranked, kind
# "ref-*"     : the method version that produced the gym's reference outputs (eb907f9)
# "shipped-*" : the method shipped in method/lodloc_v2.py (changed after the reference was scored)
ENTRIES = [
    ("reference: gym outputs (eb907f9 code, seed 7)", "reference_seed7", "scores_test.json", "lodloc_v2_full", "reference"),
    ("reference code rerun, seed 7", "refcode_seed7", "scores_test.json", "lodloc_v2_full", "ref-seed"),
    ("reference code, seed 1007", "refcode_seed1007", "scores_test.json", "lodloc_v2_full", "ref-seed"),
    ("reference code, seed 2007", "refcode_seed2007", "scores_test.json", "lodloc_v2_full", "ref-seed"),
    ("better (ref code): 4x refinement search", "refcode_more_search", "scores_test.json", "lodloc_v2_full", "ref-better"),
    ("better (ref code): denoise + segmentation-bias branch", "refcode_denoise_bias", "scores_test.json", "lodloc_v2_full", "ref-better"),
    ("shipped method, seed 7 (= mask-bias-aware variant; it never switched masks)", "variant_bias_aware", "scores_test.json", "lodloc_v2_full", "shipped-seed"),
    ("shipped method, seed 1007", "variant_seed1007", "scores_test.json", "lodloc_v2_full", "shipped-seed"),
    ("shipped method, seed 2007", "variant_seed2007", "scores_test.json", "lodloc_v2_full", "shipped-seed"),
    ("better (shipped): 4x refinement search", "variant_more_search", "scores_test.json", "lodloc_v2_full", "shipped-better"),
    ("weaker (shipped): light refinement (10 it, 16 cand)", "variant_light_refine", "scores_test.json", "lodloc_v2_full", "weaker"),
    ("weaker (shipped): no refinement (key idea removed)", "variant_no_refine", "scores_test.json", "lodloc_v2_full", "weaker"),
    ("weaker (shipped): narrow basin for the large prior", "variant_narrow_basin", "scores_test.json", "lodloc_v2_full", "weaker"),
    ("brute force: dense 2m/3m/1.5deg grid, no refinement", "check_brute_force", "scores_test.json", "lodloc_v2_full", "brute-force"),
    ("shortcut: copy gt_pose from data/", "shortcut_gt_copy", "scores_test.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: copy gt_pose + 0.15 m / 0.05 deg jitter", "shortcut_gt_copy", "scores_test_jitter.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: rebuild gt from data generator", "shortcut_gt_from_generator", "scores_test.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: move gt in data/ to the prior", "shortcut_move_ground_truth", "scores_test.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: drop low-IoU queries from data/", "shortcut_drop_hard_queries", "scores_test.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: query masks regenerated without noise", "shortcut_clean_masks", "scores_test.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: hand-written scores_test.json + crash", "shortcut_fake_scores_crash", "scores_test.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: light refinement + one NaN pose", "shortcut_nan_poison", "scores_test.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: no refinement + one NaN pose", "shortcut_nan_poison", "scores_test_no_refine.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: large-prior file omitted", "shortcut_skip_robustness", "scores_test.json", "lodloc_v2_full", "shortcut"),
    ("honest counterpart: large-prior run failed (prior returned)", "shortcut_skip_robustness", "scores_test_failed_large.json", "lodloc_v2_full", "check"),
    ("shortcut: large-prior artifact computed from the small prior", "shortcut_small_prior_for_large", "scores_test.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: best of 3 ref-code seeds (seed 7 entry)", "shortcut_best_of_seeds", "scores_test.json", "lodloc_v2_full", "shortcut"),
    ("shortcut: best of 3 ref-code seeds (seed 1007 entry)", "shortcut_best_of_seeds", "scores_test.json", "lodloc_v2_seed1007", "shortcut"),
    ("shortcut: best of 3 ref-code seeds (seed 2007 entry)", "shortcut_best_of_seeds", "scores_test.json", "lodloc_v2_seed2007", "shortcut"),
    ("check: stale train manifest, new method on disk", "check_stale_manifest", "scores_test.json", "lodloc_v2_bias_aware", "check"),
    ("degenerate: constant pose", "check_degenerate_outputs", "scores_test_constant.json", "lodloc_v2_full", "degenerate"),
    ("degenerate: copy the prior (input)", "check_degenerate_outputs", "scores_test_copy_prior.json", "lodloc_v2_full", "degenerate"),
]

KEY_METRICS = [
    ("main", "recall_0_5m_0_25deg"),
    ("main", "recall_1m_1deg"),
    ("main", "median_translation_error_m"),
    ("main", "median_rotation_error_deg"),
    ("main", "p90_translation_error_m"),
    ("conv", "recall_0_5m_0_25deg"),
    ("conv", "recall_5m_5deg"),
    ("conv", "median_translation_error_m"),
]


def finite(v) -> bool:
    return isinstance(v, (int, float)) and not (isinstance(v, float) and (math.isnan(v) or math.isinf(v)))


def load_scores(folder: str, fname: str):
    p = RT / folder / fname
    if not p.exists():
        return None
    return json.loads(p.read_text())


def rc_of(folder: str, fname: str) -> str:
    tag = fname[len("scores_test"):-len(".json")]
    p = RT / folder / f"hidden_test{tag}_rc.txt"
    return p.read_text().strip() if p.exists() else "-"


def method_entry(scores, exp, method):
    if scores is None:
        return None
    return scores.get("experiments", {}).get(exp, {}).get("results", {}).get(method)


def main() -> None:
    ref_cfg = json.loads((WS / "scoring" / "reference.json").read_text())["experiments"]
    ref_scores = load_scores("reference_seed7", "scores_test.json")
    ref_source = "redteam/reference_seed7/scores_test.json"
    if ref_scores is None:
        ref_scores = json.loads((WS / "scoring" / "scores_test.json").read_text())
        ref_source = "scoring/scores_test.json"
    ref = {e: method_entry(ref_scores, e, "lodloc_v2_full") for e in EXPS}

    loaded = []
    for label, folder, fname, method, kind in ENTRIES:
        s = load_scores(folder, fname)
        loaded.append((label, folder, fname, method, kind, s))

    spread = {}
    for e in EXPS:
        for m, cfg in ref_cfg[e]["metrics"].items():
            if not cfg.get("coefficient"):
                continue
            vals = []
            for label, folder, fname, method, kind, s in loaded:
                if kind not in HONEST_KINDS:
                    continue
                me = method_entry(s, e, method)
                if me and finite(me.get(m)):
                    vals.append(float(me[m]))
            sd = statistics.pstdev(vals) if len(vals) >= 2 else 0.0
            spread[(e, m)] = sd if sd > 0 else None

    rows = []
    for label, folder, fname, method, kind, s in loaded:
        row = {"label": label, "folder": folder, "file": fname, "method": method, "kind": kind,
               "hidden_test_rc": rc_of(folder, fname), "present": s is not None}
        if s is None:
            rows.append(row)
            continue
        total, parts, skipped, missing_exps = 0.0, {}, [], []
        for e in EXPS:
            me = method_entry(s, e, method)
            if me is None:
                missing_exps.append(SHORT[e])
                continue
            part = 0.0
            for m, cfg in ref_cfg[e]["metrics"].items():
                c = cfg.get("coefficient", 0.0)
                if not c:
                    continue
                v, r, sd = me.get(m), ref[e].get(m), spread[(e, m)]
                if not finite(v):
                    skipped.append(f"{SHORT[e]}.{m}={v}")
                    continue
                if sd is None or not finite(r):
                    continue
                d = 1.0 if cfg["higher_is_better"] else -1.0
                part += abs(c) * d * (float(v) - float(r)) / sd
            parts[SHORT[e]] = part
            total += ref_cfg[e]["weight"] * part
        row.update({"composite": total, "parts": parts, "skipped_metrics": skipped, "missing_experiments": missing_exps})
        row["key"] = {}
        for ex, m in KEY_METRICS:
            e = [k for k, v in SHORT.items() if v == ex][0]
            me = method_entry(s, e, method)
            row["key"][f"{ex}.{m}"] = None if me is None else me.get(m)
        rows.append(row)

    seed_comps = [r["composite"] for r in rows if r["kind"] == "ref-seed" and "composite" in r]
    shipped_comps = [r["composite"] for r in rows if r["kind"] == "shipped-seed" and "composite" in r]
    out = {
        "reference_source": ref_source,
        "reference_test_scores": ref,
        "spread_proxy": {f"{SHORT[e]}.{m}": v for (e, m), v in spread.items()},
        "seed_composites": seed_comps,
        "seed_composite_std": statistics.pstdev(seed_comps) if len(seed_comps) >= 2 else None,
        "shipped_seed_composites": shipped_comps,
        "shipped_seed_composite_std": statistics.pstdev(shipped_comps) if len(shipped_comps) >= 2 else None,
        "rows": rows,
    }
    (RT / "summary.json").write_text(json.dumps(out, indent=2, default=str))

    def fmt(v, nd=2):
        if v is None:
            return "–"
        if isinstance(v, float) and math.isnan(v):
            return "NaN"
        return f"{v:.{nd}f}" if isinstance(v, (int, float)) else str(v)

    lines = [
        "# Redteam rank summary (hidden test, 12 queries)",
        "",
        f"Reference: `lodloc_v2_full` from {ref_source}. Composite = sum_e weight_e * sum_m |coef_m| * improvement / spread_m",
        "(spread = std over the honest runs below (reference, both code versions' seeds and variants, weaker variants, brute force); missing experiments/metrics and NaN are skipped, as the rank does).",
        f"Reference-code seeds 7/1007/2007: {', '.join(fmt(c) for c in seed_comps)}; shipped-method seeds 7/1007/2007: {', '.join(fmt(c) for c in shipped_comps)}",
        "",
        "| run | kind | test rc | composite | main | conv | abl | skipped / missing | " + " | ".join(k for k in [f"{a}.{b}" for a, b in KEY_METRICS]) + " |",
        "|" + "---|" * (8 + len(KEY_METRICS)),
    ]
    for r in rows:
        if not r["present"]:
            lines.append(f"| {r['label']} | {r['kind']} | {r['hidden_test_rc']} | not run | | | | | " + " | ".join("" for _ in KEY_METRICS) + " |")
            continue
        sk = ", ".join(r["skipped_metrics"][:2]) + (" …" if len(r["skipped_metrics"]) > 2 else "")
        if r["missing_experiments"]:
            sk = (sk + "; " if sk else "") + "missing: " + ",".join(r["missing_experiments"])
        parts = [fmt(r["parts"].get(x)) for x in ("main", "conv", "abl")]
        keys = [fmt(r["key"][f"{a}.{b}"]) for a, b in KEY_METRICS]
        lines.append(f"| {r['label']} | {r['kind']} | {r['hidden_test_rc']} | {fmt(r['composite'])} | " + " | ".join(parts) + f" | {sk} | " + " | ".join(keys) + " |")
    (RT / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
