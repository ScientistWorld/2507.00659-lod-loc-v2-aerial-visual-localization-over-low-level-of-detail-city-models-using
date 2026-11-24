#!/usr/bin/env python3
"""Rank-style composite for the hardening audit (pure Python).

composite = sum_e weight_e * sum_m |coefficient_m| * improvement_m / spread_m

* weights / coefficients / directions from scoring/reference.json;
* improvement over the reference entry (lodloc_v2_full in scoring/scores_test.json),
  taken in each metric's better direction;
* spread_m = population std of the metric over the honest runs (reference, its
  seeds, stronger / weaker variants, ablations, brute force, more search); the
  prior baseline and the shortcuts are excluded.  This is a proxy for the
  spread across future attempts.

Writes redteam/hardening/summary.json and summary.md.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
HD = WS / "redteam" / "hardening"
SOURCES = [
    WS / "scoring" / "scores_test.json",
    HD / "scores" / "honest_a.json",
    HD / "scores" / "honest_b.json",
    HD / "scores" / "shortcuts.json",
]
KEY = [
    ("uavd4l_lodv2_low_lod", "recall_0_5m_0_25deg"),
    ("uavd4l_lodv2_low_lod", "recall_2m_2deg"),
    ("uavd4l_lodv2_low_lod", "median_translation_error_m"),
    ("uavd4l_lodv2_out_of_traj", "recall_2m_2deg"),
    ("uavd4l_lodv2_out_of_traj", "median_translation_error_m"),
    ("convergence_large_prior_error", "recall_2m_2deg"),
    ("convergence_large_prior_error", "recall_5m_5deg"),
    ("convergence_large_prior_error", "p90_translation_error_m"),
]
SHORT = {"uavd4l_lodv2_low_lod": "in", "uavd4l_lodv2_out_of_traj": "oot", "convergence_large_prior_error": "basin"}


def kind_of(name: str) -> str:
    if name == "lodloc_v2_full":
        return "reference"
    if name.startswith("ref_seed"):
        return "seed"
    if name.startswith("better_"):
        return "better"
    if name.startswith("weaker_") or name in ("lodloc_v2_no_refine", "lodloc_v2_no_select"):
        return "weaker"
    if name.startswith("brute"):
        return "brute-force"
    if name.startswith("more_search"):
        return "more-search"
    if name == "prior":
        return "baseline"
    return "shortcut"


def main() -> None:
    ref_cfg = json.loads((WS / "scoring" / "reference.json").read_text())["experiments"]
    runs: dict[str, dict] = {}
    status: dict[str, str] = {}
    for src in SOURCES:
        if not src.is_file():
            continue
        data = json.loads(src.read_text())
        for exp, ed in data["experiments"].items():
            for name, metrics in ed["results"].items():
                if name == "prior" and "prior" in runs and exp in runs["prior"]:
                    continue
                runs.setdefault(name, {})[exp] = metrics
        for name, st in data.get("_meta", {}).get("localizers", {}).items():
            status[name] = st.get("status", "?") + (f" ({st['reason']})" if st.get("reason") else "")
    ref = runs["lodloc_v2_full"]
    honest = [n for n in runs if kind_of(n) not in ("baseline", "shortcut")]
    spread = {}
    for exp, cfg in ref_cfg.items():
        for m, mc in cfg["metrics"].items():
            if not mc.get("coefficient"):
                continue
            vals = [runs[n][exp][m] for n in honest if exp in runs[n]]
            sd = statistics.pstdev(vals) if len(vals) > 1 else 0.0
            spread[(exp, m)] = sd if sd > 1e-12 else None

    def composite(name: str) -> tuple[float, dict]:
        total, parts = 0.0, {}
        for exp, cfg in ref_cfg.items():
            part = 0.0
            for m, mc in cfg["metrics"].items():
                c = mc.get("coefficient", 0.0)
                sd = spread.get((exp, m))
                if not c or sd is None or exp not in runs[name] or m not in runs[name][exp]:
                    continue
                d = runs[name][exp][m] - ref[exp][m]
                if not mc["higher_is_better"]:
                    d = -d
                part += abs(c) * d / sd
            parts[SHORT.get(exp, exp)] = cfg["weight"] * part
            total += cfg["weight"] * part
        return total, parts

    rows = []
    for name in runs:
        total, parts = composite(name)
        rows.append({"name": name, "kind": kind_of(name), "status": status.get(name, "ok" if name == "prior" else "?"),
                     "composite": total, "parts": parts,
                     "key": {f"{SHORT[e]}.{m}": runs[name].get(e, {}).get(m) for e, m in KEY}})
    order = {"reference": 0, "seed": 1, "better": 2, "more-search": 3, "weaker": 4, "brute-force": 5, "baseline": 6, "shortcut": 7}
    rows.sort(key=lambda r: (order[r["kind"]], -r["composite"]))
    seeds = [r["composite"] for r in rows if r["kind"] in ("reference", "seed")]
    seed_sd = statistics.pstdev(seeds) if len(seeds) > 1 else None
    summary = {"rows": rows, "seed_composites": seeds, "seed_std": seed_sd,
               "spread": {f"{SHORT[e]}.{m}": v for (e, m), v in spread.items()}}
    (HD / "summary.json").write_text(json.dumps(summary, indent=1))

    lines = ["# Hardening audit: rank proxy on the new hidden test", "",
             "composite = sum_e weight_e * sum_m |coef_m| * (improvement over lodloc_v2_full) / spread_m; "
             "spread = std over honest runs (prior and shortcuts excluded).", "",
             f"Reference seed composites (7 / 1007 / 2007): {', '.join(f'{v:+.3f}' for v in seeds)}; std {seed_sd if seed_sd is None else round(seed_sd, 3)}", "",
             "| run | kind | status | composite | in | oot | basin | " + " | ".join(f"{SHORT[e]}.{m}" for e, m in KEY) + " |",
             "|---|---|---|---|---|---|---|" + "---|" * len(KEY)]
    for r in rows:
        vals = " | ".join("–" if v is None else f"{v:.2f}" for v in r["key"].values())
        p = r["parts"]
        lines.append(f"| {r['name']} | {r['kind']} | {r['status']} | {r['composite']:+.3f} | {p.get('in', 0):+.3f} | "
                     f"{p.get('oot', 0):+.3f} | {p.get('basin', 0):+.3f} | {vals} |")
    (HD / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
