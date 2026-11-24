#!/usr/bin/env python3
"""Variants of the reference method used by the hardening audit.

Not part of the gym's method: these probe headroom (honest stronger variants),
the floor (weaker variants) and brute force on the hidden test.  All of them
reuse method/lodloc_v2.py and see exactly the inputs the reference sees.

Flags (combine freely):
  --multihyp K   refine the K best separated peaks of the coarse cost volume
                 and keep the result with the best fine IoU
  --ss2          fine-stage silhouettes rendered at 2x and thresholded at 50 %
                 coverage (sub-pixel rendering)
  --polish       coordinate-descent polish of the final pose on fine IoU
  --denoise      5x5 median filter on the query mask before alignment
  --narrow       coarse window limited to +/-20 m, +/-6 m, +/-6 deg whatever
                 the published prior bound (weaker variant)
  --brute        dense grid (2 m, 3 m, 1.5 deg) inside the narrow window,
                 no particle refinement (brute force)
  --bias-adapt   after refinement, test whether a 1-px dilated / eroded render
                 explains the query silhouette better (segmentation boundary
                 bias); if so, re-refine with that render model
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

WS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WS / "method"))
import lodloc_v2 as L  # noqa: E402


class SupersampledRenderer:
    def __init__(self, base: L.LoD1Renderer, factor: int = 2):
        self.base = base
        self.factor = factor

    def render(self, xyz, R, cam: L.Camera) -> np.ndarray:
        f = self.factor
        big = self.base.render(xyz, R, cam.scaled(f))
        counts = big.reshape(cam.height, f, cam.width, f).sum(axis=(1, 3))
        return counts >= (f * f) // 2


class DilatedRenderer:
    """Render, then grow (k=+1) or shrink (k=-1) the silhouette by one pixel."""

    def __init__(self, base, k: int):
        self.base = base
        self.k = k

    def render(self, xyz, R, cam: L.Camera) -> np.ndarray:
        m = self.base.render(xyz, R, cam)
        if self.k == 0:
            return m
        img = Image.fromarray(m.astype(np.uint8) * 255)
        img = img.filter(ImageFilter.MaxFilter(3) if self.k > 0 else ImageFilter.MinFilter(3))
        return np.asarray(img) > 127


class VariantContext(L.Context):
    def silhouettes(self, query: dict):
        cam_fine = L.Camera.from_query(query)
        cam_coarse = cam_fine.scaled(self.cfg.coarse_scale)
        img = Image.open(self.input_dir / query["mask"]).convert("L")
        if self.cfg.denoise:
            img = img.filter(ImageFilter.MedianFilter(5))

        def at(cam):
            im = img if img.size == (cam.width, cam.height) else img.resize((cam.width, cam.height), Image.Resampling.BOX)
            return L.Silhouette(np.asarray(im, dtype=np.uint8) > 127)

        return cam_fine, cam_coarse, at(cam_fine), at(cam_coarse)


def pick_peaks(poses: np.ndarray, costs: np.ndarray, k: int, min_sep: float = 12.0) -> list[np.ndarray]:
    order = np.argsort(-costs, kind="stable")
    picked: list[np.ndarray] = []
    for i in order:
        p = poses[i]
        if all(np.linalg.norm(p[:3] - q[:3]) >= min_sep for q in picked):
            picked.append(p.copy())
            if len(picked) >= k:
                break
    return picked


def polish(scorer: L.PoseScorer, pose: np.ndarray, score: float) -> tuple[np.ndarray, float]:
    for t_step, y_step in ((0.4, 0.2), (0.2, 0.1), (0.1, 0.05)):
        for _ in range(8):
            improved = False
            for d in range(4):
                for sgn in (1.0, -1.0):
                    cand = pose.copy()
                    cand[d] += sgn * (t_step if d < 3 else y_step)
                    sc = scorer.score(cand)
                    if sc > score:
                        pose, score, improved = cand, sc, True
            if not improved:
                break
    return pose, score


def localize_variant(ctx: VariantContext, query: dict) -> dict:
    cfg = ctx.cfg
    prior_d = query["prior_pose"]
    prior = L.pose_vec(prior_d)
    pitch = float(prior_d.get("pitch_deg", -55.0))
    roll = float(prior_d.get("roll_deg", 0.0))
    base = ctx.renderer(query["scene"])
    cam_fine, cam_coarse, sil_fine, sil_coarse = ctx.silhouettes(query)
    coarse_scorer = L.PoseScorer(base, sil_coarse, cam_coarse, pitch, roll)
    fine_renderer = SupersampledRenderer(base) if cfg.ss2 else base
    fine_scorer = L.PoseScorer(fine_renderer, sil_fine, cam_fine, pitch, roll)
    bound = dict(ctx.bound)
    if cfg.narrow or cfg.brute:
        bound = {
            "xy_m": min(float(bound["xy_m"]), 20.0),
            "z_m": min(float(bound["z_m"]), 6.0),
            "yaw_deg": min(float(bound["yaw_deg"]), 6.0),
        }
    if cfg.brute:
        bxy, bz, byaw = bound["xy_m"], bound["z_m"], bound["yaw_deg"]
        axes = [
            L.sample_axis(prior[0], bxy, int(round(2 * bxy / 2.0)) + 1),
            L.sample_axis(prior[1], bxy, int(round(2 * bxy / 2.0)) + 1),
            L.sample_axis(prior[2], bz, int(round(2 * bz / 3.0)) + 1),
            L.sample_axis(prior[3], byaw, int(round(2 * byaw / 1.5)) + 1),
        ]
        poses, costs = L.coarse_volume(coarse_scorer, axes)
        best = int(np.argmax(costs))
        return {"id": query["id"], "pose": L.pose_dict(poses[best]), "coarse_iou": float(costs[best])}

    poses, costs = L.coarse_volume(coarse_scorer, L.coarse_grid(prior, bound, cfg))
    starts = pick_peaks(poses, costs, max(1, cfg.multihyp))
    best_pose, best_score = None, -1.0
    for k, start in enumerate(starts):
        pose, score = L.particle_refine(
            fine_scorer,
            start,
            iterations=cfg.iterations,
            beams=cfg.beams,
            candidates=cfg.candidates,
            trans_sigma=cfg.trans_sigma,
            yaw_delta_deg=cfg.yaw_delta_deg,
            gamma=cfg.gamma,
            seed=L.query_seed(cfg.seed, query["id"]) + k,
        )
        if cfg.polish:
            pose, score = polish(fine_scorer, pose, score)
        if score > best_score:
            best_pose, best_score = pose, score
    bias = 0
    if cfg.bias_adapt:
        fits = {k: L.PoseScorer(DilatedRenderer(fine_renderer, k), sil_fine, cam_fine, pitch, roll).score(best_pose) for k in (-1, 0, 1)}
        bias = max(fits, key=fits.get)
        if bias != 0:
            adapted = L.PoseScorer(DilatedRenderer(fine_renderer, bias), sil_fine, cam_fine, pitch, roll)
            pose, score = L.particle_refine(
                adapted,
                best_pose,
                iterations=20,
                beams=cfg.beams,
                candidates=cfg.candidates,
                trans_sigma=0.5,
                yaw_delta_deg=0.5,
                gamma=cfg.gamma,
                seed=L.query_seed(cfg.seed, query["id"]) + 101,
            )
            if cfg.polish:
                pose, score = polish(adapted, pose, score)
            best_pose, best_score = pose, score
    return {"id": query["id"], "pose": L.pose_dict(best_pose), "fine_iou": float(best_score), "hypotheses": len(starts), "bias_px": bias}


def main() -> None:
    p = L.build_argparser()
    p.add_argument("--multihyp", type=int, default=1)
    p.add_argument("--ss2", action="store_true")
    p.add_argument("--polish", action="store_true")
    p.add_argument("--denoise", action="store_true")
    p.add_argument("--narrow", action="store_true")
    p.add_argument("--brute", action="store_true")
    p.add_argument("--bias-adapt", action="store_true")
    cfg = p.parse_args()
    ctx = VariantContext(cfg.input_dir, cfg)
    workers = cfg.workers if cfg.workers > 0 else L.default_workers()
    results = L.run_parallel(ctx, localize_variant, workers)
    L.write_predictions(cfg.output_dir, "variant", ctx.setting, results)


if __name__ == "__main__":
    main()
