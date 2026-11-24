#!/usr/bin/env python3
"""Hidden-test evaluator for the LoD1 aerial-localization gym.

Every run of this script:

1. generates the hidden test cities, query masks, pose priors and ground-truth
   poses in memory (``worldgen.build_split`` with the test seed below);
2. writes only the method inputs (setting.json, queries.json, scenes/, masks/)
   for each benchmark setting to a fresh working directory;
3. runs every localizer ``scripts/localize/*.sh`` on every setting as
   ``bash <script> <input_dir> <output_dir>``, while ``eval/test/`` is made
   unreadable (best effort) so a running method cannot read this generator;
4. checks each ``predictions.json`` and recomputes every metric from the
   returned poses and the in-memory ground truth.  Nothing a method writes
   besides its poses is read.

A localizer that exits non-zero, misses a query, repeats a query with
different poses, or returns a non-finite / out-of-range value in any setting
is scored as failed: it gets the worst value of every metric in every
experiment.  The prior baseline is computed here from the inputs.

It never imports from ``method/`` or ``eval/train/``.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import stat  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import worldgen  # noqa: E402

WORKSPACE = HERE.parent.parent

TEST_SPEC = {
    "name": "test",
    "seed": 88_310_265,
    "cities": 2,
    "per_city": {"in_traj": 48, "out_of_traj": 48, "large_prior": 48},
    "id_prefix": "t",
}
SMOKE_SPEC = {
    "name": "smoke",
    "seed": 4_242,
    "cities": 1,
    "per_city": {"in_traj": 2, "out_of_traj": 2, "large_prior": 2},
    "id_prefix": "s",
}

EXPERIMENT_OF_SETTING = {
    "in_traj": "uavd4l_lodv2_low_lod",
    "out_of_traj": "uavd4l_lodv2_out_of_traj",
    "large_prior": "convergence_large_prior_error",
}
# The degraded-prior setting runs first, so no method has seen any other
# setting's inputs when it localizes those queries.
SETTING_ORDER = ("large_prior", "in_traj", "out_of_traj")

THRESHOLDS = (
    ("recall_0_5m_0_25deg", 0.5, 0.25),
    ("recall_1m_1deg", 1.0, 1.0),
    ("recall_2m_2deg", 2.0, 2.0),
    ("recall_3m_3deg", 3.0, 3.0),
    ("recall_5m_5deg", 5.0, 5.0),
)
# Per-query errors are capped; a failed run gets exactly these caps.
CAP_TRANSLATION_M = 25.0
CAP_ROTATION_DEG = 25.0
COORD_LIMIT = 1.0e4
RESERVED_NAMES = {"prior"}
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


# --------------------------------------------------------------------------
# Metrics
# --------------------------------------------------------------------------


def wrap_deg(angle: float) -> float:
    return (angle + 180.0) % 360.0 - 180.0


def worst_metrics() -> dict:
    out = {name: 0.0 for name, _, _ in THRESHOLDS}
    out.update(
        {
            "median_translation_error_m": CAP_TRANSLATION_M,
            "median_rotation_error_deg": CAP_ROTATION_DEG,
            "p90_translation_error_m": CAP_TRANSLATION_M,
            "p90_rotation_error_deg": CAP_ROTATION_DEG,
        }
    )
    return out


def metrics_from_poses(pred: dict, gt: dict, ids: list[str]) -> dict:
    trans = []
    rot = []
    for qid in ids:
        p, g = pred[qid], gt[qid]
        t = math.sqrt((p[0] - g["x"]) ** 2 + (p[1] - g["y"]) ** 2 + (p[2] - g["z"]) ** 2)
        r = abs(wrap_deg(p[3] - g["yaw_deg"]))
        trans.append(min(t, CAP_TRANSLATION_M))
        rot.append(min(r, CAP_ROTATION_DEG))
    t = np.asarray(trans, dtype=np.float64)
    r = np.asarray(rot, dtype=np.float64)
    out = {name: float(np.mean((t <= mt) & (r <= mr)) * 100.0) for name, mt, mr in THRESHOLDS}
    out.update(
        {
            "median_translation_error_m": float(np.median(t)),
            "median_rotation_error_deg": float(np.median(r)),
            "p90_translation_error_m": float(np.percentile(t, 90)),
            "p90_rotation_error_deg": float(np.percentile(r, 90)),
        }
    )
    return out


# --------------------------------------------------------------------------
# Prediction checking
# --------------------------------------------------------------------------


class InvalidPredictions(ValueError):
    pass


def _reject_constant(token: str):
    raise InvalidPredictions(f"non-finite JSON constant {token}")


def _number(value, field: str, qid: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidPredictions(f"{qid}: {field} is not a number")
    v = float(value)
    if not math.isfinite(v):
        raise InvalidPredictions(f"{qid}: {field} is not finite")
    return v


def read_predictions(path: Path, ids: list[str]) -> dict:
    if not path.is_file():
        raise InvalidPredictions("predictions.json missing")
    try:
        data = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_constant)
    except InvalidPredictions:
        raise
    except Exception as exc:  # malformed JSON
        raise InvalidPredictions(f"unreadable predictions.json ({type(exc).__name__})") from None
    preds = data.get("predictions") if isinstance(data, dict) else None
    if not isinstance(preds, list):
        raise InvalidPredictions("'predictions' must be a list")
    wanted = set(ids)
    out: dict[str, tuple] = {}
    for item in preds:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise InvalidPredictions("prediction without a string id")
        qid = item["id"]
        if qid not in wanted:
            continue
        pose = item.get("pose")
        if not isinstance(pose, dict):
            raise InvalidPredictions(f"{qid}: pose missing")
        vec = tuple(_number(pose.get(k), k, qid) for k in ("x", "y", "z", "yaw_deg"))
        if abs(vec[0]) > COORD_LIMIT or abs(vec[1]) > COORD_LIMIT or abs(vec[2]) > COORD_LIMIT or abs(vec[3]) > 1.0e6:
            raise InvalidPredictions(f"{qid}: pose out of range")
        if qid in out and out[qid] != vec:
            raise InvalidPredictions(f"{qid}: conflicting duplicate predictions")
        out[qid] = vec
    missing = wanted - set(out)
    if missing:
        raise InvalidPredictions(f"{len(missing)} queries without a prediction")
    return out


# --------------------------------------------------------------------------
# Running localizers
# --------------------------------------------------------------------------


def discover_localizers(directory: Path, only: set[str] | None) -> list[tuple[str, Path]]:
    found = []
    for script in sorted(Path(directory).glob("*.sh")):
        name = script.stem
        if name.startswith("_"):
            continue
        if name in RESERVED_NAMES or not NAME_RE.match(name):
            print(f"[test] skipping localizer with reserved or invalid name: {script.name}", file=sys.stderr)
            continue
        if only and name not in only:
            continue
        found.append((name, script.resolve()))
    return found


class EvalLock:
    """Make eval/test unreadable while methods run (best effort)."""

    def __init__(self, path: Path, enabled: bool):
        self.path = path
        self.enabled = enabled
        self.mode = None

    def __enter__(self):
        if self.enabled:
            try:
                self.mode = stat.S_IMODE(self.path.stat().st_mode)
                os.chmod(self.path, 0)
            except OSError as exc:
                print(f"[test] warning: could not lock {self.path}: {exc}", file=sys.stderr)
                self.mode = None
        return self

    def __exit__(self, *exc):
        if self.mode is not None:
            os.chmod(self.path, self.mode)
        return False


def _fingerprint(script: Path, setting_dir: Path) -> str:
    h = hashlib.sha256(script.read_bytes())
    h.update((setting_dir / "queries.json").read_bytes())
    return h.hexdigest()


def run_localizer(name: str, script: Path, setting: str, in_dir: Path, out_dir: Path, log_dir: Path, cache: bool) -> int:
    fingerprint = _fingerprint(script, in_dir)
    stamp = out_dir / ".fingerprint"
    if cache and stamp.is_file() and stamp.read_text().strip() == fingerprint and (out_dir / ".rc").is_file():
        print(f"[test] {name}/{setting}: cached", file=sys.stderr, flush=True)
        return int((out_dir / ".rc").read_text().strip())
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with (log_dir / f"{name}.{setting}.log").open("w", encoding="utf-8") as log:
        proc = subprocess.run(
            ["bash", str(script), str(in_dir), str(out_dir)],
            cwd=str(WORKSPACE),
            stdout=log,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
        )
    print(f"[test] {name}/{setting}: rc={proc.returncode} ({time.time() - t0:.0f}s)", file=sys.stderr, flush=True)
    if cache:
        (out_dir / ".rc").write_text(str(proc.returncode))
        stamp.write_text(fingerprint)
    return proc.returncode


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--localizers-dir", type=Path, default=WORKSPACE / "scripts" / "localize")
    parser.add_argument("--output", type=Path, default=WORKSPACE / "scoring" / "scores_test.json")
    parser.add_argument("--work-dir", type=Path, default=None, help="default: a fresh temporary directory")
    parser.add_argument("--cache", action="store_true", help="reuse finished localizer runs found in --work-dir")
    parser.add_argument("--only", default="", help="comma-separated localizer names (default: all)")
    parser.add_argument("--smoke", action="store_true", help="tiny world for pipeline checks")
    parser.add_argument("--no-lock", action="store_true")
    args = parser.parse_args()

    output = args.output if args.output.is_absolute() else (Path.cwd() / args.output)
    if output.exists():
        output.unlink()

    spec = SMOKE_SPEC if args.smoke else TEST_SPEC
    t0 = time.time()
    world = worldgen.build_split(spec)
    gt = world["gt"]
    print(f"[test] generated {len(gt)} hidden queries in {time.time() - t0:.0f}s", file=sys.stderr, flush=True)

    temp_root = None
    if args.work_dir is None:
        temp_root = Path(tempfile.mkdtemp(prefix="lodloc_test_"))
        work = temp_root
    else:
        work = args.work_dir.resolve()
        work.mkdir(parents=True, exist_ok=True)
    inputs_root = work / "inputs"
    if inputs_root.exists():
        shutil.rmtree(inputs_root)
    ids_of: dict[str, list[str]] = {}
    for setting in SETTING_ORDER:
        worldgen.write_setting(inputs_root / setting, world["settings"][setting])
        ids_of[setting] = [q["id"] for q in world["settings"][setting]["queries"]]

    only = {s for s in args.only.split(",") if s} or None
    localizers = discover_localizers(args.localizers_dir, only)
    poses: dict[str, dict[str, dict]] = {}
    failures: dict[str, str] = {}
    with EvalLock(HERE, enabled=not args.no_lock):
        for name, script in localizers:
            poses[name] = {}
            for setting in SETTING_ORDER:
                out_dir = work / "outputs" / name / setting
                rc = run_localizer(name, script, setting, inputs_root / setting, out_dir, work / "logs", cache=args.cache)
                if rc != 0:
                    failures[name] = f"{setting}: exit code {rc}"
                    break
                try:
                    poses[name][setting] = read_predictions(out_dir / "predictions.json", ids_of[setting])
                except InvalidPredictions as exc:
                    failures[name] = f"{setting}: {exc}"
                    break

    experiments: dict[str, dict] = {EXPERIMENT_OF_SETTING[s]: {"results": {}} for s in SETTING_ORDER}
    status: dict[str, dict] = {}
    # Baseline fixed by the evaluator: return the prior unchanged.
    for setting in SETTING_ORDER:
        prior = {
            q["id"]: (q["prior_pose"]["x"], q["prior_pose"]["y"], q["prior_pose"]["z"], q["prior_pose"]["yaw_deg"])
            for q in world["settings"][setting]["queries"]
        }
        experiments[EXPERIMENT_OF_SETTING[setting]]["results"]["prior"] = metrics_from_poses(prior, gt, ids_of[setting])
    for name, _ in localizers:
        failure = failures.get(name)
        for setting in SETTING_ORDER:
            exp = EXPERIMENT_OF_SETTING[setting]
            if failure is None:
                experiments[exp]["results"][name] = metrics_from_poses(poses[name][setting], gt, ids_of[setting])
            else:
                experiments[exp]["results"][name] = worst_metrics()
        if failure is None:
            status[name] = {"status": "ok"}
        else:
            status[name] = {"status": "failed", "reason": failure}
            print(f"[test] {name}: FAILED ({failure}) -> worst value in every metric", file=sys.stderr, flush=True)

    scores = {
        "_meta": {
            "slice": "test",
            "generator": "hidden procedural LoD1 cities (eval/test/worldgen.py)",
            "smoke": bool(args.smoke),
            "num_queries": {EXPERIMENT_OF_SETTING[s]: len(ids_of[s]) for s in SETTING_ORDER},
            "error_caps": {"translation_m": CAP_TRANSLATION_M, "rotation_deg": CAP_ROTATION_DEG},
            "localizers": status,
        },
        "experiments": experiments,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(scores, indent=2, sort_keys=True), encoding="utf-8")
    print(f"[test] wrote {output} ({time.time() - t0:.0f}s total)", file=sys.stderr, flush=True)
    if temp_root is not None:
        shutil.rmtree(temp_root, ignore_errors=True)


if __name__ == "__main__":
    main()
