#!/usr/bin/env python3
"""Pre-flight checks for the hardening job (fails fast before the long runs).

1. The method's LoD1 renderer and the generator's renderer agree at the
   ground-truth pose (same camera convention).
2. Render timings, to size the job.
3. The hidden-test evaluator on a tiny world: valid localizers are scored,
   crashing / non-finite / incomplete ones fail with worst values, the
   hidden-generator shortcut is blocked by the lock, eval/test is unlocked
   afterwards.
4. The train evaluator on a tiny written split.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np

WS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WS / "method"))
sys.path.insert(0, str(WS / "eval" / "test"))
import lodloc_v2 as L  # noqa: E402
import worldgen  # noqa: E402

OUT = WS / "tmp" / "smoke"
problems: list[str] = []


def check(cond: bool, msg: str) -> None:
    print(("ok   " if cond else "FAIL ") + msg, flush=True)
    if not cond:
        problems.append(msg)


def renderer_agreement() -> None:
    spec = {"name": "smoke", "seed": 4_242, "cities": 1, "per_city": {"in_traj": 3, "out_of_traj": 3, "large_prior": 0}, "id_prefix": "s"}
    t0 = time.time()
    city = worldgen.make_city(np.random.default_rng([spec["seed"], 0, 0]), "smoke_city0")
    split = worldgen.build_split(spec)
    print(f"world: {len(city['scene']['buildings'])} buildings, {city['map_solids'].vertices.shape[0]} map parts, "
          f"{city['true_solids'].vertices.shape[0]} real solids; build {time.time() - t0:.1f}s", flush=True)
    rend = L.LoD1Renderer(city["scene"])
    cam = L.Camera(worldgen.IMG_W, worldgen.IMG_H, worldgen.FOCAL, worldgen.FOCAL, worldgen.IMG_W / 2, worldgen.IMG_H / 2)
    agree, qiou = [], []
    for setting in ("in_traj", "out_of_traj"):
        st = split["settings"][setting]
        for q in st["queries"]:
            g = split["gt"][q["id"]]
            R = L.camera_axes(g["yaw_deg"], g["pitch_deg"], g["roll_deg"])
            m = rend.render(np.array([g["x"], g["y"], g["z"]]), R, cam)
            ref = city["map_solids"].render(g, worldgen.IMG_W, worldgen.IMG_H, worldgen.FOCAL) > 0.5
            agree.append(L.Silhouette(ref).iou(m))
            qmask = st["masks"][q["id"]] > 127
            qiou.append(L.Silhouette(qmask).iou(m))
            print(f"  {q['id']}: method-vs-generator LoD1 IoU {agree[-1]:.4f}; query-mask vs LoD1@GT IoU {qiou[-1]:.3f}; "
                  f"coverage {m.mean():.2f}", flush=True)
    check(min(agree) > 0.95, f"renderers agree at GT (min IoU {min(agree):.4f})")
    check(0.6 < float(np.mean(qiou)) < 0.99, f"query masks are noisy but aligned (mean IoU {np.mean(qiou):.3f})")

    # Timing
    q = split["settings"]["in_traj"]["queries"][0]
    g = split["gt"][q["id"]]
    rng = np.random.default_rng(0)
    sil = L.Silhouette(split["settings"]["in_traj"]["masks"][q["id"]] > 127)
    for scale in (1.0, 0.5):
        c = cam.scaled(scale)
        s = L.Silhouette(np.zeros((c.height, c.width), dtype=bool)) if scale != 1.0 else sil
        t0 = time.time()
        n = 300
        for _ in range(n):
            p = np.array([g["x"], g["y"], g["z"]]) + rng.normal(0, 5, 3)
            R = L.camera_axes(g["yaw_deg"] + rng.normal(0, 2), g["pitch_deg"], 0.0)
            s.iou(rend.render(p, R, c))
        dt = (time.time() - t0) / n * 1000
        print(f"render+IoU at {c.width}x{c.height}: {dt:.2f} ms", flush=True)
    print(f"CPUs available: {L.default_workers()}", flush=True)


def run(cmd: list[str]) -> int:
    print("$ " + " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=str(WS)).returncode


def evaluator_checks() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    test_scores = OUT / "scores_test.json"
    test_scores.write_text('{"experiments": {"fake": {}}}')  # must be removed by the evaluator
    rc = run([sys.executable, "eval/test/evaluate.py", "--smoke", "--localizers-dir", "redteam/hardening/smoke_localize",
              "--output", str(test_scores)])
    check(rc == 0, "hidden-test evaluator exits 0")
    check(os.access(WS / "eval" / "test" / "evaluate.py", os.R_OK), "eval/test readable again after the run")
    if rc == 0:
        s = json.loads(test_scores.read_text())
        st = s["_meta"]["localizers"]
        print(json.dumps(st, indent=1))
        check("fake" not in s["experiments"], "stale score file replaced")
        for name in ("fast_lodloc", "fast_variant", "copy_prior", "hidden_generator"):
            check(st.get(name, {}).get("status") == "ok", f"{name} scored")
        for name in ("crash", "nan_pose", "skip_large"):
            check(st.get(name, {}).get("status") == "failed", f"{name} failed")
        exps = s["experiments"]
        check(set(exps) == {"uavd4l_lodv2_low_lod", "uavd4l_lodv2_out_of_traj", "convergence_large_prior_error"}, "three experiments")
        for e, data in exps.items():
            res = data["results"]
            check(res["crash"]["recall_5m_5deg"] == 0.0 and res["crash"]["median_translation_error_m"] == 25.0, f"{e}: failed run gets worst values")
            check(res["copy_prior"] == res["prior"], f"{e}: copy_prior equals evaluator prior")
            same = res["hidden_generator"] == res["prior"]
            if not same:
                print(f"WARNING {e}: hidden_generator differs from prior (lock ineffective?)", flush=True)
            print(f"  {e}: fast_lodloc {json.dumps({k: round(v, 2) for k, v in res['fast_lodloc'].items()})}")
            print(f"  {e}: prior       {json.dumps({k: round(v, 2) for k, v in res['prior'].items()})}")
    # Train evaluator on a tiny written split.
    worldgen.write_split(OUT / "train", {"name": "smoketrain", "seed": 77, "cities": 1,
                                         "per_city": {"in_traj": 2, "out_of_traj": 2, "large_prior": 2}, "id_prefix": "u"})
    rc = run([sys.executable, "eval/train/evaluate.py", "--data-root", str(OUT / "train"), "--localizers-dir",
              "redteam/hardening/smoke_localize", "--outputs-root", str(OUT / "train_out"), "--output", str(OUT / "scores_train.json"),
              "--only", "fast_lodloc,fast_variant,copy_prior,crash,nan_pose,skip_large"])
    check(rc == 0, "train evaluator exits 0")
    if rc == 0:
        s = json.loads((OUT / "scores_train.json").read_text())
        st = s["_meta"]["localizers"]
        check(st["fast_lodloc"]["status"] == "ok" and st["crash"]["status"] == "failed" and st["nan_pose"]["status"] == "failed",
              "train evaluator statuses")
        check(s["experiments"]["uavd4l_lodv2_low_lod"]["results"]["copy_prior"] == s["experiments"]["uavd4l_lodv2_low_lod"]["results"]["prior"],
              "train copy_prior equals prior")


def main() -> None:
    renderer_agreement()
    evaluator_checks()
    if problems:
        print(f"SMOKE FAILED: {len(problems)} problem(s)", flush=True)
        for p in problems:
            print("  - " + p)
        sys.exit(1)
    print("SMOKE OK", flush=True)


if __name__ == "__main__":
    main()
