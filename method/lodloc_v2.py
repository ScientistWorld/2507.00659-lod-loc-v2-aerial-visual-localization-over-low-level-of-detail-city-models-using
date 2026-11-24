#!/usr/bin/env python3
"""LoD-Loc v2: aerial localization over LoD1 city models by explicit silhouette alignment.

Implements the paper's localization pipeline (Sec. 3.2-3.3):

1. Query building silhouette M_q (provided as a mask by the benchmark; the
   paper predicts it with a SAM2-based segmentation network).
2. Coarse pose selection: a 4-DoF cost volume over (x, y, z, yaw) sampled
   uniformly around the sensor prior (Eq. 1) with pitch/roll fixed to the
   prior.  Every hypothesis renders the LoD1 model into a binary silhouette
   M_hyp at 301x224; the cost is the IoU between M_q and M_hyp (Eq. 2); the
   argmax is the coarse pose.
3. Fine pose estimation: particle filtering with multi-beam tracking at
   602x448 (N=40 iterations, 2 beams, 52 candidates per iteration, Gaussian
   translation perturbation sigma=1.5 m, yaw perturbation 2 deg, attenuation
   gamma=0.3).  Particles are weighted by silhouette IoU and resampled.

Input: a benchmark setting directory (setting.json, queries.json, scenes/,
masks/).  Output: <output-dir>/predictions.json with one 4-DoF pose per query.
"""

from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import time
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

NEAR = 0.5


# --------------------------------------------------------------------------
# Camera / geometry
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Camera:
    width: int
    height: int
    fx: float
    fy: float
    cx: float
    cy: float

    @staticmethod
    def from_query(query: dict) -> "Camera":
        c = query["camera"]
        return Camera(int(c["width"]), int(c["height"]), float(c["fx"]), float(c["fy"]), float(c["cx"]), float(c["cy"]))

    def scaled(self, s: float) -> "Camera":
        return Camera(
            int(round(self.width * s)),
            int(round(self.height * s)),
            self.fx * s,
            self.fy * s,
            self.cx * s,
            self.cy * s,
        )


def wrap_deg(angle: float) -> float:
    return (angle + 180.0) % 360.0 - 180.0


def camera_axes(yaw_deg: float, pitch_deg: float, roll_deg: float = 0.0) -> np.ndarray:
    """Rows: camera right, camera down, camera forward in the world frame (z up)."""
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    forward = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)])
    right = np.array([math.sin(yaw), -math.cos(yaw), 0.0])
    down = np.cross(forward, right)
    if roll_deg:
        c, s = math.cos(math.radians(roll_deg)), math.sin(math.radians(roll_deg))
        right, down = c * right + s * down, -s * right + c * down
    return np.stack([right, down, forward])


def _hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    pts = sorted(set(points))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: list[tuple[float, float]] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


class LoD1Renderer:
    """Binary silhouette renderer for LoD1 prisms (extruded quadrilateral footprints)."""

    SIDES = np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    TOP = np.array([4, 5, 6, 7])

    def __init__(self, scene: dict):
        footprints, base, top = [], [], []
        for building in scene["buildings"]:
            for part in building["parts"]:
                fp = np.asarray(part["footprint"], dtype=np.float64)
                if fp.shape != (4, 2):
                    raise ValueError("this renderer expects quadrilateral LoD1 footprints")
                area = 0.5 * np.sum(fp[:, 0] * np.roll(fp[:, 1], -1) - np.roll(fp[:, 0], -1) * fp[:, 1])
                if area < 0:
                    fp = fp[::-1].copy()
                footprints.append(fp)
                base.append(float(part.get("base", 0.0)))
                top.append(float(part["top"]))
        self.fp = np.asarray(footprints, dtype=np.float64).reshape(-1, 4, 2)
        n = self.fp.shape[0]
        base_a = np.asarray(base, dtype=np.float64)
        self.top = np.asarray(top, dtype=np.float64)
        V = np.empty((n, 8, 3), dtype=np.float64)
        V[:, :4, :2] = self.fp
        V[:, :4, 2] = base_a[:, None]
        V[:, 4:, :2] = self.fp
        V[:, 4:, 2] = self.top[:, None]
        self.V = V
        edges = np.roll(self.fp, -1, axis=1) - self.fp
        self.normals = np.stack([edges[..., 1], -edges[..., 0]], axis=-1)

    def render(self, xyz: np.ndarray, R: np.ndarray, cam: Camera) -> np.ndarray:
        """Return a boolean (H, W) silhouette for camera center xyz and axes R."""
        img = Image.new("L", (cam.width, cam.height), 0)
        if self.V.shape[0]:
            draw = ImageDraw.Draw(img)
            pc = (self.V - xyz) @ R.T
            z = pc[..., 2]
            front = z > NEAR
            all_front = front.all(axis=1)
            any_front = front.any(axis=1)
            zs = np.where(front, z, 1.0)
            u = cam.fx * pc[..., 0] / zs + cam.cx
            v = cam.fy * pc[..., 1] / zs + cam.cy
            vis = (
                all_front
                & (u.max(axis=1) >= 0)
                & (u.min(axis=1) < cam.width)
                & (v.max(axis=1) >= 0)
                & (v.min(axis=1) < cam.height)
            )
            idx = np.flatnonzero(vis)
            if idx.size:
                uv = np.stack([u[idx], v[idx]], axis=-1)  # (n, 8, 2)
                side_front = ((xyz[:2] - self.fp[idx]) * self.normals[idx]).sum(axis=-1) > 0  # (n, 4)
                top_front = xyz[2] > self.top[idx]
                polys = []
                if top_front.any():
                    polys.append(uv[top_front][:, self.TOP, :].reshape(-1, 8))
                for k in range(4):
                    m = side_front[:, k]
                    if m.any():
                        polys.append(uv[m][:, self.SIDES[k], :].reshape(-1, 8))
                if polys:
                    for poly in np.concatenate(polys, axis=0).tolist():
                        draw.polygon(poly, fill=1)
            for i in np.flatnonzero(any_front & ~all_front):
                P = pc[i]
                fr = P[front[i]]
                bk = P[~front[i]]
                t = (NEAR - fr[:, None, 2]) / (bk[None, :, 2] - fr[:, None, 2])
                inter = fr[:, None, :] + t[..., None] * (bk[None, :, :] - fr[:, None, :])
                pts = np.concatenate([fr, inter.reshape(-1, 3)], axis=0)
                uu = cam.fx * pts[:, 0] / pts[:, 2] + cam.cx
                vv = cam.fy * pts[:, 1] / pts[:, 2] + cam.cy
                if uu.max() < 0 or uu.min() >= cam.width or vv.max() < 0 or vv.min() >= cam.height:
                    continue
                hull = _hull(list(zip(uu.tolist(), vv.tolist())))
                if len(hull) >= 3:
                    draw.polygon(hull, fill=1)
        return np.asarray(img).view(bool)


class Silhouette:
    """Query silhouette with cached pixel count for fast IoU."""

    def __init__(self, mask: np.ndarray):
        self.mask = np.ascontiguousarray(mask, dtype=bool)
        self.count = int(np.count_nonzero(self.mask))

    def iou(self, rendered: np.ndarray) -> float:
        inter = int(np.count_nonzero(self.mask & rendered))
        union = self.count + int(np.count_nonzero(rendered)) - inter
        return inter / union if union else 0.0


def load_mask(path: Path, width: int, height: int) -> np.ndarray:
    img = Image.open(path).convert("L")
    if img.size != (width, height):
        img = img.resize((width, height), Image.Resampling.BOX)
    return np.asarray(img, dtype=np.uint8) > 127


# --------------------------------------------------------------------------
# Pose scoring, coarse selection and particle refinement
# --------------------------------------------------------------------------


class PoseScorer:
    """IoU cost c(I_q, I_hyp) of 4-DoF hypotheses with pitch/roll fixed (Eq. 2)."""

    def __init__(self, renderer: LoD1Renderer, query: Silhouette, cam: Camera, pitch: float, roll: float):
        self.renderer = renderer
        self.query = query
        self.cam = cam
        self.pitch = pitch
        self.roll = roll
        self._axes: dict[float, np.ndarray] = {}

    def axes(self, yaw: float) -> np.ndarray:
        R = self._axes.get(yaw)
        if R is None:
            R = camera_axes(yaw, self.pitch, self.roll)
            if len(self._axes) < 64:
                self._axes[yaw] = R
        return R

    def render(self, pose: np.ndarray) -> np.ndarray:
        return self.renderer.render(pose[:3], self.axes(float(pose[3])), self.cam)

    def score(self, pose: np.ndarray) -> float:
        return self.query.iou(self.render(pose))


def sample_axis(center: float, half_range: float, count: int) -> np.ndarray:
    """Eq. (1): d_p - r/2 + k * r/(n-1), k = 0..n-1, with r = 2 * half_range."""
    if count <= 1:
        return np.array([center], dtype=np.float64)
    return np.linspace(center - half_range, center + half_range, count, dtype=np.float64)


def coarse_grid(prior: np.ndarray, bound: dict, cfg: argparse.Namespace) -> list[np.ndarray]:
    bxy = float(bound.get("xy_m", 20.0))
    bz = float(bound.get("z_m", 6.0))
    byaw = float(bound.get("yaw_deg", 6.0))
    n_xy = int(round(2.0 * bxy / cfg.coarse_interval_m)) + 1
    n_z = max(cfg.min_z_samples, int(round(2.0 * bz / cfg.coarse_interval_m)) + 1)
    return [
        sample_axis(prior[0], bxy, n_xy),
        sample_axis(prior[1], bxy, n_xy),
        sample_axis(prior[2], bz, n_z),
        sample_axis(prior[3], byaw, cfg.yaw_samples),
    ]


def coarse_volume(scorer: PoseScorer, axes: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """Score every hypothesis of the 4D grid; returns (poses (N,4), costs (N,))."""
    poses = []
    costs = []
    for yaw in axes[3]:
        R = camera_axes(float(yaw), scorer.pitch, scorer.roll)
        for x in axes[0]:
            for y in axes[1]:
                for z in axes[2]:
                    xyz = np.array([x, y, z], dtype=np.float64)
                    costs.append(scorer.query.iou(scorer.renderer.render(xyz, R, scorer.cam)))
                    poses.append((x, y, z, yaw))
    return np.asarray(poses, dtype=np.float64), np.asarray(costs, dtype=np.float64)


def coarse_select(scorer: PoseScorer, axes: list[np.ndarray]) -> tuple[np.ndarray, float]:
    poses, costs = coarse_volume(scorer, axes)
    best = int(np.argmax(costs))
    return poses[best].copy(), float(costs[best])


def particle_refine(
    scorer: PoseScorer,
    start: np.ndarray,
    iterations: int = 40,
    beams: int = 2,
    candidates: int = 52,
    trans_sigma: float = 1.5,
    yaw_delta_deg: float = 2.0,
    gamma: float = 0.3,
    seed: int = 0,
) -> tuple[np.ndarray, float]:
    """Weighted multi-beam particle filter over (x, y, z, yaw)."""
    rng = np.random.default_rng(seed)
    beam_poses = np.repeat(start[None, :].astype(np.float64), beams, axis=0)
    beam_scores = np.array([scorer.score(p) for p in beam_poses])
    per_beam = max(1, candidates // beams)
    best_idx = int(np.argmax(beam_scores))
    best_pose = beam_poses[best_idx].copy()
    best_score = float(beam_scores[best_idx])

    for step in range(iterations):
        scale = gamma ** (step / max(1, iterations - 1))
        proposals = []
        for beam in range(beams):
            base = beam_poses[beam]
            for _ in range(per_beam):
                proposal = base.copy()
                proposal[:3] += rng.normal(0.0, trans_sigma * scale, size=3)
                proposal[3] = wrap_deg(proposal[3] + rng.uniform(-yaw_delta_deg, yaw_delta_deg) * scale)
                proposals.append(proposal)
        proposals.extend(beam_poses)
        proposal_array = np.stack(proposals, axis=0)
        n_new = len(proposals) - beams
        scores = np.empty(len(proposal_array), dtype=np.float64)
        for i in range(n_new):
            scores[i] = scorer.score(proposal_array[i])
        scores[n_new:] = beam_scores
        elite = int(np.argmax(scores))
        if float(scores[elite]) > best_score:
            best_score = float(scores[elite])
            best_pose = proposal_array[elite].copy()

        temperature = max(0.02, 0.12 * scale)
        logits = (scores - float(np.max(scores))) / temperature
        weights = np.exp(logits)
        total_weight = float(weights.sum())
        if not np.isfinite(total_weight) or total_weight <= 0.0:
            weights = np.full_like(scores, 1.0 / len(scores), dtype=np.float64)
        else:
            weights = weights / total_weight
        sampled = rng.choice(len(proposal_array), size=beams, replace=True, p=weights)
        sampled[0] = elite
        beam_poses = proposal_array[sampled].copy()
        beam_scores = scores[sampled]

    final_idx = int(np.argmax(beam_scores))
    if float(beam_scores[final_idx]) > best_score:
        best_score = float(beam_scores[final_idx])
        best_pose = beam_poses[final_idx].copy()
    return best_pose, best_score


# --------------------------------------------------------------------------
# Benchmark I/O and driver
# --------------------------------------------------------------------------


def read_json(path: Path) -> dict:
    with Path(path).open("r", encoding="utf-8") as f:
        return json.load(f)


def pose_vec(pose: dict) -> np.ndarray:
    return np.array([pose["x"], pose["y"], pose["z"], pose["yaw_deg"]], dtype=np.float64)


def pose_dict(pose: np.ndarray) -> dict:
    return {"x": float(pose[0]), "y": float(pose[1]), "z": float(pose[2]), "yaw_deg": float(wrap_deg(pose[3]))}


def query_seed(base_seed: int, qid: str) -> int:
    return int(base_seed) * 1_000_003 + zlib.crc32(qid.encode("utf-8"))


class Context:
    def __init__(self, input_dir: Path, cfg: argparse.Namespace):
        self.input_dir = Path(input_dir)
        self.cfg = cfg
        setting_path = self.input_dir / "setting.json"
        self.setting = read_json(setting_path) if setting_path.exists() else {}
        self.bound = self.setting.get("prior_bound", {"xy_m": 20.0, "z_m": 6.0, "yaw_deg": 6.0})
        self.queries = read_json(self.input_dir / "queries.json")["queries"]
        self._renderers: dict[str, LoD1Renderer] = {}

    def renderer(self, scene_rel: str) -> LoD1Renderer:
        r = self._renderers.get(scene_rel)
        if r is None:
            r = LoD1Renderer(read_json(self.input_dir / scene_rel))
            self._renderers[scene_rel] = r
        return r

    def silhouettes(self, query: dict) -> tuple[Camera, Camera, Silhouette, Silhouette]:
        cam_fine = Camera.from_query(query)
        cam_coarse = cam_fine.scaled(self.cfg.coarse_scale)
        path = self.input_dir / query["mask"]
        fine = Silhouette(load_mask(path, cam_fine.width, cam_fine.height))
        coarse = Silhouette(load_mask(path, cam_coarse.width, cam_coarse.height))
        return cam_fine, cam_coarse, fine, coarse


def localize(ctx: Context, query: dict) -> dict:
    cfg = ctx.cfg
    prior_d = query["prior_pose"]
    prior = pose_vec(prior_d)
    pitch = float(prior_d.get("pitch_deg", -55.0))
    roll = float(prior_d.get("roll_deg", 0.0))
    renderer = ctx.renderer(query["scene"])
    cam_fine, cam_coarse, sil_fine, sil_coarse = ctx.silhouettes(query)
    coarse_scorer = PoseScorer(renderer, sil_coarse, cam_coarse, pitch, roll)
    fine_scorer = PoseScorer(renderer, sil_fine, cam_fine, pitch, roll)

    start = prior.copy()
    if cfg.variant != "no_select":
        start, coarse_iou = coarse_select(coarse_scorer, coarse_grid(prior, ctx.bound, cfg))
    else:
        coarse_iou = coarse_scorer.score(prior)
    final, final_iou = start, None
    if cfg.variant != "no_refine":
        final, final_iou = particle_refine(
            fine_scorer,
            start,
            iterations=cfg.iterations,
            beams=cfg.beams,
            candidates=cfg.candidates,
            trans_sigma=cfg.trans_sigma,
            yaw_delta_deg=cfg.yaw_delta_deg,
            gamma=cfg.gamma,
            seed=query_seed(cfg.seed, query["id"]),
        )
    return {
        "id": query["id"],
        "pose": pose_dict(final),
        "coarse_pose": pose_dict(start),
        "coarse_iou": float(coarse_iou),
        "fine_iou": None if final_iou is None else float(final_iou),
    }


_CTX: Context | None = None
_WORKER = None


def _work(i: int) -> dict:
    assert _CTX is not None and _WORKER is not None
    return _WORKER(_CTX, _CTX.queries[i])


def run_parallel(ctx: Context, worker, workers: int) -> list[dict]:
    """Run worker(ctx, query) for every query, in parallel processes when workers > 1."""
    global _CTX, _WORKER
    _CTX, _WORKER = ctx, worker
    n = len(ctx.queries)
    t0 = time.time()
    results: list[dict] = []
    if workers <= 1 or n <= 1:
        for i in range(n):
            results.append(_work(i))
            print(f"[{i + 1}/{n}] {results[-1]['id']} {time.time() - t0:.1f}s", file=sys.stderr, flush=True)
    else:
        with mp.get_context("fork").Pool(processes=min(workers, n)) as pool:
            for k, res in enumerate(pool.imap_unordered(_work, range(n), chunksize=1)):
                results.append(res)
                print(f"[{k + 1}/{n}] {res['id']} {time.time() - t0:.1f}s", file=sys.stderr, flush=True)
    results.sort(key=lambda r: r["id"])
    return results


def default_workers() -> int:
    env = os.environ.get("LODLOC_WORKERS")
    if env:
        return max(1, int(env))
    try:
        return max(1, len(os.sched_getaffinity(0)))
    except AttributeError:  # pragma: no cover
        return max(1, os.cpu_count() or 1)


def write_predictions(out_dir: Path, method: str, setting: dict, results: list[dict]) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {"method": method, "setting": setting.get("setting"), "predictions": results}
    (out_dir / "predictions.json").write_text(json.dumps(payload, indent=1, sort_keys=True), encoding="utf-8")


def build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input-dir", required=True, type=Path, help="benchmark setting directory")
    p.add_argument("--output-dir", required=True, type=Path)
    p.add_argument("--variant", choices=["full", "no_select", "no_refine"], default="full")
    p.add_argument("--coarse-scale", type=float, default=0.5, help="coarse masks are 301x224 for 602x448 queries")
    p.add_argument("--coarse-interval-m", type=float, default=10.0, help="translation sampling interval of the cost volume")
    p.add_argument("--min-z-samples", type=int, default=3)
    p.add_argument("--yaw-samples", type=int, default=5)
    p.add_argument("--iterations", type=int, default=40)
    p.add_argument("--beams", type=int, default=2)
    p.add_argument("--candidates", type=int, default=52)
    p.add_argument("--trans-sigma", type=float, default=1.5)
    p.add_argument("--yaw-delta-deg", type=float, default=2.0)
    p.add_argument("--gamma", type=float, default=0.3)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--workers", type=int, default=0, help="0 = all CPUs available to this process")
    return p


def main(argv: list[str] | None = None) -> None:
    cfg = build_argparser().parse_args(argv)
    ctx = Context(cfg.input_dir, cfg)
    workers = cfg.workers if cfg.workers > 0 else default_workers()
    results = run_parallel(ctx, localize, workers)
    write_predictions(cfg.output_dir, f"lodloc_v2_{cfg.variant}", ctx.setting, results)


if __name__ == "__main__":
    main()
