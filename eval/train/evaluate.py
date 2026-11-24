#!/usr/bin/env python3
"""Train-split evaluator for the LoD1 aerial-localization gym.

Runs every localizer ``scripts/localize/*.sh`` on every visible training
setting under ``data/lodcity/train/`` (``bash <script> <input_dir>
<output_dir>``), checks the returned poses and scores them against
``data/lodcity/train/ground_truth.json``.  Outputs are kept under
``outputs/train/<method>/<setting>/`` for inspection.

Scoring rules are the same as on the hidden test: a localizer that exits
non-zero, misses a query, or returns a non-finite / out-of-range pose in any
setting gets the worst value of every metric in every experiment, and the
prior baseline is computed by the evaluator itself.

It never imports from ``method/`` or ``eval/test/``.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

WORKSPACE = Path(__file__).resolve().parents[2]

EXPERIMENTS = {
    "in_traj": "uavd4l_lodv2_low_lod",
    "out_of_traj": "uavd4l_lodv2_out_of_traj",
    "large_prior": "convergence_large_prior_error",
}
SETTING_ORDER = ("large_prior", "in_traj", "out_of_traj")
RECALLS = (
    ("recall_0_5m_0_25deg", 0.5, 0.25),
    ("recall_1m_1deg", 1.0, 1.0),
    ("recall_2m_2deg", 2.0, 2.0),
    ("recall_3m_3deg", 3.0, 3.0),
    ("recall_5m_5deg", 5.0, 5.0),
)
MAX_T = 25.0
MAX_R = 25.0
NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


def angle_diff(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def failed_metrics() -> dict:
    m = {key: 0.0 for key, _, _ in RECALLS}
    m["median_translation_error_m"] = MAX_T
    m["median_rotation_error_deg"] = MAX_R
    m["p90_translation_error_m"] = MAX_T
    m["p90_rotation_error_deg"] = MAX_R
    return m


def score(poses: dict, truth: dict, ids: list[str]) -> dict:
    te = np.array(
        [
            min(MAX_T, math.dist(poses[q][:3], (truth[q]["x"], truth[q]["y"], truth[q]["z"])))
            for q in ids
        ]
    )
    re_ = np.array([min(MAX_R, angle_diff(poses[q][3], truth[q]["yaw_deg"])) for q in ids])
    m = {key: 100.0 * float(np.mean((te <= t) & (re_ <= r))) for key, t, r in RECALLS}
    m["median_translation_error_m"] = float(np.median(te))
    m["median_rotation_error_deg"] = float(np.median(re_))
    m["p90_translation_error_m"] = float(np.percentile(te, 90))
    m["p90_rotation_error_deg"] = float(np.percentile(re_, 90))
    return m


def _no_constants(token):
    raise ValueError(f"non-finite constant {token}")


def load_poses(path: Path, ids: list[str]) -> dict:
    """Return {id: (x, y, z, yaw)}; raise ValueError on anything invalid."""
    data = json.loads(path.read_text(encoding="utf-8"), parse_constant=_no_constants)
    items = data["predictions"]
    if not isinstance(items, list):
        raise ValueError("predictions is not a list")
    need = set(ids)
    poses: dict[str, tuple] = {}
    for item in items:
        qid = item["id"]
        if qid not in need:
            continue
        vals = []
        for key in ("x", "y", "z", "yaw_deg"):
            v = item["pose"][key]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):
                raise ValueError(f"{qid}: invalid {key}")
            vals.append(float(v))
        if max(abs(vals[0]), abs(vals[1]), abs(vals[2])) > 1.0e4 or abs(vals[3]) > 1.0e6:
            raise ValueError(f"{qid}: pose out of range")
        tup = tuple(vals)
        if qid in poses and poses[qid] != tup:
            raise ValueError(f"{qid}: conflicting duplicates")
        poses[qid] = tup
    if need - set(poses):
        raise ValueError(f"{len(need - set(poses))} queries without a prediction")
    return poses


def localizers(directory: Path, only: set[str] | None) -> list[tuple[str, Path]]:
    out = []
    for script in sorted(directory.glob("*.sh")):
        name = script.stem
        if name.startswith("_") or name == "prior" or not NAME_PATTERN.match(name):
            continue
        if only and name not in only:
            continue
        out.append((name, script.resolve()))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-root", type=Path, default=WORKSPACE / "data" / "lodcity" / "train")
    ap.add_argument("--localizers-dir", type=Path, default=WORKSPACE / "scripts" / "localize")
    ap.add_argument("--outputs-root", type=Path, default=WORKSPACE / "outputs" / "train")
    ap.add_argument("--output", type=Path, default=WORKSPACE / "scoring" / "scores_train.json")
    ap.add_argument("--only", default="", help="comma-separated localizer names (default: all)")
    ap.add_argument("--reuse", action="store_true", help="score existing outputs instead of re-running localizers")
    args = ap.parse_args()

    data_root = args.data_root.resolve()
    truth = json.loads((data_root / "ground_truth.json").read_text(encoding="utf-8"))["poses"]
    queries = {}
    for setting in SETTING_ORDER:
        queries[setting] = json.loads((data_root / setting / "queries.json").read_text(encoding="utf-8"))["queries"]
    ids = {s: [q["id"] for q in queries[s]] for s in SETTING_ORDER}

    only = {x for x in args.only.split(",") if x} or None
    found = localizers(args.localizers_dir, only)
    poses: dict[str, dict] = {}
    failed: dict[str, str] = {}
    for name, script in found:
        poses[name] = {}
        for setting in SETTING_ORDER:
            out_dir = (args.outputs_root / name / setting).resolve()
            if not args.reuse:
                if out_dir.exists():
                    shutil.rmtree(out_dir)
                out_dir.mkdir(parents=True)
                t0 = time.time()
                with (out_dir.parent / f"{setting}.log").open("w", encoding="utf-8") as log:
                    rc = subprocess.run(
                        ["bash", str(script), str(data_root / setting), str(out_dir)],
                        cwd=str(WORKSPACE),
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        stdin=subprocess.DEVNULL,
                    ).returncode
                print(f"[train] {name}/{setting}: rc={rc} ({time.time() - t0:.0f}s)", file=sys.stderr, flush=True)
                if rc != 0:
                    failed[name] = f"{setting}: exit code {rc}"
                    break
            try:
                poses[name][setting] = load_poses(out_dir / "predictions.json", ids[setting])
            except Exception as exc:  # any malformed output fails the run
                failed[name] = f"{setting}: {type(exc).__name__}: {exc}"
                break

    experiments = {EXPERIMENTS[s]: {"results": {}} for s in SETTING_ORDER}
    for setting in SETTING_ORDER:
        prior = {
            q["id"]: (q["prior_pose"]["x"], q["prior_pose"]["y"], q["prior_pose"]["z"], q["prior_pose"]["yaw_deg"])
            for q in queries[setting]
        }
        experiments[EXPERIMENTS[setting]]["results"]["prior"] = score(prior, truth, ids[setting])
    status = {}
    for name, _ in found:
        for setting in SETTING_ORDER:
            res = experiments[EXPERIMENTS[setting]]["results"]
            res[name] = failed_metrics() if name in failed else score(poses[name][setting], truth, ids[setting])
        status[name] = {"status": "failed", "reason": failed[name]} if name in failed else {"status": "ok"}
        if name in failed:
            print(f"[train] {name}: FAILED ({failed[name]})", file=sys.stderr, flush=True)

    out = {
        "_meta": {
            "slice": "train",
            "data_root": str(data_root.relative_to(WORKSPACE)) if data_root.is_relative_to(WORKSPACE) else str(data_root),
            "num_queries": {EXPERIMENTS[s]: len(ids[s]) for s in SETTING_ORDER},
            "error_caps": {"translation_m": MAX_T, "rotation_deg": MAX_R},
            "localizers": status,
        },
        "experiments": experiments,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2, sort_keys=True), encoding="utf-8")
    print(f"[train] wrote {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
