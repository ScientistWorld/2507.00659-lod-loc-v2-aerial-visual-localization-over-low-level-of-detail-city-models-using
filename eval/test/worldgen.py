#!/usr/bin/env python3
"""World generator for the LoD1 aerial-localization gym (hidden-test side).

Builds procedural cities, query camera poses, noisy pose priors and query
building-silhouette masks.  Each city has two descriptions:

* the LoD1 map handed to methods: extruded rectangular footprints with one
  flat height per part (what a nationwide LoD1 model provides), and
* the "real" city the query masks are rendered from: footprints and heights
  that differ from the map by survey-level errors, gable roofs, rooftop
  superstructures, buildings missing from the map and stale map buildings.

Query masks imitate a building-segmentation network: the real silhouette is
rendered with 4x supersampling, blurred, thresholded with a spatially varying
boundary bias, and corrupted with ragged edges, false-positive blobs (trees,
vehicles, non-building structures), holes, missed buildings and speckle.

The hidden test calls :func:`build_split` in memory with its own seed; the
visible training split under ``data/lodcity/train`` was written once with
:func:`write_split` and a different seed.  Nothing here imports from
``method/``.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

IMG_W = 602
IMG_H = 448
FOV_DEG = 64.0
FOCAL = 0.5 * IMG_W / math.tan(math.radians(FOV_DEG) / 2.0)
NEAR = 0.5
SUPERSAMPLE = 4
CITY_HALF = 300.0
QUERY_REGION_HALF = 150.0

# Viewpoint / prior regimes.  "small" priors follow the error statistics the
# paper reports for its sensor priors (median translation error 6.48 m /
# 1.63 deg in-trajectory, 11.1 m / 0.92 deg out-of-trajectory).  The large
# prior is the paper's convergence-basin protocol (uniform per-axis error),
# with Delta = 100 m in x/y and a scaled 20 m in altitude.
REGIMES = {
    "in_traj": {
        "alt": (70.0, 100.0),
        "pitch": (-62.0, -48.0),
        "prior": "small",
        "t_median": 6.48,
        "t_sd": 0.87,
        "yaw_sd": 2.4,
    },
    "out_of_traj": {
        "alt": (100.0, 140.0),
        "pitch": (-52.0, -40.0),
        "prior": "small",
        "t_median": 11.1,
        "t_sd": 2.27,
        "yaw_sd": 1.36,
    },
    "large_prior": {
        "alt": (70.0, 100.0),
        "pitch": (-62.0, -48.0),
        "prior": "box",
        "box_xy": 100.0,
        "box_z": 20.0,
        "yaw_sd": 2.4,
    },
}

# Nominal prior-error envelope published to methods for each setting.
SETTING_BOUNDS = {
    "in_traj": {"xy_m": 20.0, "z_m": 6.0, "yaw_deg": 6.0},
    "out_of_traj": {"xy_m": 20.0, "z_m": 8.0, "yaw_deg": 6.0},
    "large_prior": {"xy_m": 100.0, "z_m": 20.0, "yaw_deg": 6.0},
}

SETTING_DESCRIPTIONS = {
    "in_traj": "In-trajectory queries with sensor-grade pose priors.",
    "out_of_traj": "Out-of-trajectory queries (different altitude and viewing-angle band) with sensor-grade pose priors.",
    "large_prior": "In-trajectory viewpoints with a degraded prior: uniform translation error of up to +/-100 m in x and y and +/-20 m in altitude.",
}

SETTINGS = ("in_traj", "out_of_traj", "large_prior")
REGIME_CODE = {"in_traj": "i", "out_of_traj": "o", "large_prior": "l"}

TRAIN_SPEC = {
    "name": "train",
    "seed": 5_120_417,
    "cities": 2,
    "per_city": {"in_traj": 16, "out_of_traj": 16, "large_prior": 16},
    "id_prefix": "r",
}


# --------------------------------------------------------------------------
# Geometry helpers
# --------------------------------------------------------------------------


def wrap_deg(angle: float) -> float:
    return (angle + 180.0) % 360.0 - 180.0


def camera_axes(yaw_deg: float, pitch_deg: float, roll_deg: float = 0.0) -> np.ndarray:
    """Rows: camera right, camera down, camera forward (world frame, z up)."""
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    forward = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)])
    right = np.array([math.sin(yaw), -math.cos(yaw), 0.0])
    down = np.cross(forward, right)
    if roll_deg:
        c, s = math.cos(math.radians(roll_deg)), math.sin(math.radians(roll_deg))
        right, down = c * right + s * down, -s * right + c * down
    return np.stack([right, down, forward])


def convex_hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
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


def rect_corners(cx: float, cy: float, hw: float, hh: float, ang: float) -> np.ndarray:
    """Counter-clockwise corners of a rotated rectangle (ang in radians)."""
    c, s = math.cos(ang), math.sin(ang)
    local = np.array([[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]], dtype=np.float64)
    rot = np.array([[c, -s], [s, c]])
    return local @ rot.T + np.array([cx, cy])


class SolidSet:
    """Convex solids (vertex sets, padded to 8 vertices) with building ids."""

    def __init__(self, solids: list[np.ndarray], building_ids: list[int]):
        padded = []
        for verts in solids:
            v = np.asarray(verts, dtype=np.float64)
            if v.shape[0] < 8:
                v = np.concatenate([v, np.repeat(v[-1:], 8 - v.shape[0], axis=0)], axis=0)
            padded.append(v)
        self.vertices = np.stack(padded) if padded else np.zeros((0, 8, 3))
        self.building_ids = np.asarray(building_ids, dtype=np.int64)

    def render(
        self,
        pose: dict,
        width: int,
        height: int,
        focal: float,
        supersample: int = 1,
        exclude_buildings: set[int] | None = None,
    ) -> np.ndarray:
        """Return per-pixel coverage in [0, 1] at (height, width)."""
        ss = int(supersample)
        W, H = width * ss, height * ss
        f = focal * ss
        cx, cy = W / 2.0, H / 2.0
        C = np.array([pose["x"], pose["y"], pose["z"]], dtype=np.float64)
        R = camera_axes(pose["yaw_deg"], pose["pitch_deg"], pose.get("roll_deg", 0.0))
        img = Image.new("L", (W, H), 0)
        draw = ImageDraw.Draw(img)
        if len(self.vertices):
            pc = (self.vertices - C) @ R.T
            z = pc[..., 2]
            front = z > NEAR
            any_front = front.any(axis=1)
            all_front = front.all(axis=1)
            zs = np.where(front, z, 1.0)
            u = f * pc[..., 0] / zs + cx
            v = f * pc[..., 1] / zs + cy
            in_box = (u.max(axis=1) >= 0) & (u.min(axis=1) <= W) & (v.max(axis=1) >= 0) & (v.min(axis=1) <= H)
            candidates = np.flatnonzero(any_front & (in_box | ~all_front))
            for i in candidates:
                if exclude_buildings and int(self.building_ids[i]) in exclude_buildings:
                    continue
                if all_front[i]:
                    uu, vv = u[i], v[i]
                else:
                    P = pc[i]
                    fr = P[front[i]]
                    bk = P[~front[i]]
                    t = (NEAR - fr[:, None, 2]) / (bk[None, :, 2] - fr[:, None, 2])
                    inter = fr[:, None, :] + t[..., None] * (bk[None, :, :] - fr[:, None, :])
                    pts = np.concatenate([fr, inter.reshape(-1, 3)], axis=0)
                    uu = f * pts[:, 0] / pts[:, 2] + cx
                    vv = f * pts[:, 1] / pts[:, 2] + cy
                    if uu.max() < 0 or uu.min() > W or vv.max() < 0 or vv.min() > H:
                        continue
                hull = convex_hull(list(zip(uu.tolist(), vv.tolist())))
                if len(hull) >= 3:
                    draw.polygon(hull, fill=255)
        arr = np.asarray(img, dtype=np.float32) / 255.0
        if ss > 1:
            arr = arr.reshape(height, ss, width, ss).mean(axis=(1, 3))
        return arr


# --------------------------------------------------------------------------
# City generation
# --------------------------------------------------------------------------


def _bands(rng: np.random.Generator, half: float) -> list[tuple[float, float]]:
    out = []
    x = -half - rng.uniform(0.0, 30.0)
    while x < half:
        block = rng.uniform(32.0, 62.0)
        street = rng.uniform(8.0, 18.0)
        out.append((x, x + block))
        x += block + street
    return out


def _building_rects(rng: np.random.Generator, bx0: float, bx1: float, by0: float, by1: float) -> list[tuple[float, float, float, float, float]]:
    """Local-frame parts (cx, cy, hw, hh, height_scale) for one building."""
    w, h = bx1 - bx0, by1 - by0
    shape = rng.choice(3, p=[0.62, 0.28, 0.10])
    parts = []
    if shape == 0 or w < 14 or h < 14:
        sw = w * rng.uniform(0.6, 1.0)
        sh = h * rng.uniform(0.6, 1.0)
        cx = bx0 + sw / 2 + rng.uniform(0.0, w - sw)
        cy = by0 + sh / 2 + rng.uniform(0.0, h - sh)
        parts.append((cx, cy, sw / 2, sh / 2, 1.0))
    elif shape == 1:
        d1 = h * rng.uniform(0.35, 0.55)
        d2 = w * rng.uniform(0.35, 0.55)
        side_y = rng.random() < 0.5
        side_x = rng.random() < 0.5
        y_strip = (by0, by0 + d1) if side_y else (by1 - d1, by1)
        parts.append(((bx0 + bx1) / 2, sum(y_strip) / 2, w / 2, d1 / 2, 1.0))
        x_strip = (bx0, bx0 + d2) if side_x else (bx1 - d2, bx1)
        scale = 1.0 if rng.random() < 0.6 else rng.uniform(0.5, 0.9)
        parts.append((sum(x_strip) / 2, (by0 + by1) / 2, d2 / 2, h / 2, scale))
    else:
        d = h * rng.uniform(0.3, 0.45)
        e = w * rng.uniform(0.25, 0.35)
        parts.append(((bx0 + bx1) / 2, by0 + d / 2, w / 2, d / 2, 1.0))
        parts.append((bx0 + e / 2, (by0 + by1) / 2, e / 2, h / 2, rng.uniform(0.6, 1.0)))
        parts.append((bx1 - e / 2, (by0 + by1) / 2, e / 2, h / 2, rng.uniform(0.6, 1.0)))
    return parts


def make_city(rng: np.random.Generator, name: str, half: float = CITY_HALF) -> dict:
    """Return {'scene': LoD1 map dict, 'map_solids': SolidSet, 'true_solids': SolidSet}."""
    theta = rng.uniform(0.0, math.pi / 2.0)
    ct, st = math.cos(theta), math.sin(theta)

    def to_world(lx: float, ly: float) -> tuple[float, float]:
        return ct * lx - st * ly, st * lx + ct * ly

    scene_buildings = []
    map_solids: list[np.ndarray] = []
    map_ids: list[int] = []
    true_solids: list[np.ndarray] = []
    true_ids: list[int] = []
    bid = 0
    x_bands = _bands(rng, half)
    y_bands = _bands(rng, half)
    for x0, x1 in x_bands:
        for y0, y1 in y_bands:
            if rng.random() < 0.10:
                continue
            nx = int(rng.integers(1, 4)) if (x1 - x0) > 40 else int(rng.integers(1, 3))
            ny = int(rng.integers(1, 3))
            lot_w = (x1 - x0) / nx
            lot_h = (y1 - y0) / ny
            for i in range(nx):
                for j in range(ny):
                    if rng.random() < 0.12:
                        continue
                    lx0 = x0 + i * lot_w
                    ly0 = y0 + j * lot_h
                    sb = rng.uniform(1.0, 4.0, size=4)
                    bx0, bx1 = lx0 + sb[0], lx0 + lot_w - sb[1]
                    by0, by1 = ly0 + sb[2], ly0 + lot_h - sb[3]
                    if bx1 - bx0 < 6.0 or by1 - by0 < 6.0:
                        continue
                    rects = _building_rects(rng, bx0, bx1, by0, by1)
                    height = float(np.clip(math.exp(rng.normal(math.log(16.0), 0.45)), 5.0, 55.0))
                    tilt = math.radians(rng.normal(0.0, 4.0)) if rng.random() < 0.3 else 0.0
                    bcx = (bx0 + bx1) / 2
                    bcy = (by0 + by1) / 2
                    in_map = rng.random() >= 0.02
                    in_world = rng.random() >= 0.02 if in_map else True
                    parts_json = []
                    for (pcx, pcy, hw, hh, hscale) in rects:
                        # Local rotation of the building about its center.
                        dx, dy = pcx - bcx, pcy - bcy
                        rx = bcx + math.cos(tilt) * dx - math.sin(tilt) * dy
                        ry = bcy + math.sin(tilt) * dx + math.cos(tilt) * dy
                        wx, wy = to_world(rx, ry)
                        ang = theta + tilt
                        part_h = max(4.0, height * hscale)
                        # ---- real building part ----
                        t_cx = wx + rng.normal(0.0, 0.2)
                        t_cy = wy + rng.normal(0.0, 0.2)
                        t_hw = max(1.5, hw + rng.normal(0.0, 0.2))
                        t_hh = max(1.5, hh + rng.normal(0.0, 0.2))
                        t_ang = ang + math.radians(rng.normal(0.0, 0.4))
                        gable = min(t_hw, t_hh) < 9.0 and rng.random() < 0.18
                        ridge = rng.uniform(1.5, 4.0) if gable else 0.0
                        eave = max(3.0, part_h - (0.5 * ridge if gable else 0.0) + rng.normal(0.0, 0.6))
                        corners = rect_corners(t_cx, t_cy, t_hw, t_hh, t_ang)
                        if in_world:
                            box = np.concatenate(
                                [np.column_stack([corners, np.zeros(4)]), np.column_stack([corners, np.full(4, eave)])]
                            )
                            true_solids.append(box)
                            true_ids.append(bid)
                            if gable:
                                c, s = math.cos(t_ang), math.sin(t_ang)
                                if t_hw >= t_hh:
                                    ends = [(-t_hw, 0.0), (t_hw, 0.0)]
                                else:
                                    ends = [(0.0, -t_hh), (0.0, t_hh)]
                                ridge_pts = [
                                    (t_cx + c * ex - s * ey, t_cy + s * ex + c * ey, eave + ridge) for ex, ey in ends
                                ]
                                roof = np.concatenate([np.column_stack([corners, np.full(4, eave)]), np.array(ridge_pts)])
                                true_solids.append(roof)
                                true_ids.append(bid)
                            elif t_hw * t_hh * 4.0 > 80.0 and rng.random() < 0.5:
                                for _ in range(int(rng.integers(1, 4))):
                                    shw = rng.uniform(1.0, 3.0)
                                    shh = rng.uniform(1.0, 3.0)
                                    if shw > t_hw - 0.5 or shh > t_hh - 0.5:
                                        continue
                                    ox = rng.uniform(-t_hw + shw + 0.5, t_hw - shw - 0.5)
                                    oy = rng.uniform(-t_hh + shh + 0.5, t_hh - shh - 0.5)
                                    c, s = math.cos(t_ang), math.sin(t_ang)
                                    scx = t_cx + c * ox - s * oy
                                    scy = t_cy + s * ox + c * oy
                                    sc = rect_corners(scx, scy, shw, shh, t_ang)
                                    top = eave + rng.uniform(1.2, 3.5)
                                    true_solids.append(
                                        np.concatenate(
                                            [np.column_stack([sc, np.full(4, eave)]), np.column_stack([sc, np.full(4, top)])]
                                        )
                                    )
                                    true_ids.append(bid)
                        # ---- LoD1 map part (survey-level simplification) ----
                        m_corners = rect_corners(
                            t_cx + rng.normal(0.0, 0.25),
                            t_cy + rng.normal(0.0, 0.25),
                            max(1.5, t_hw + rng.normal(0.0, 0.25)),
                            max(1.5, t_hh + rng.normal(0.0, 0.25)),
                            t_ang + math.radians(rng.normal(0.0, 0.4)),
                        )
                        m_top = max(3.0, eave + (ridge * rng.uniform(0.3, 0.7) if gable else 0.0) + rng.normal(0.0, 0.7))
                        if in_map:
                            parts_json.append(
                                {
                                    "footprint": [[round(float(a), 3), round(float(b), 3)] for a, b in m_corners],
                                    "base": 0.0,
                                    "top": round(float(m_top), 3),
                                }
                            )
                            map_solids.append(
                                np.concatenate(
                                    [np.column_stack([m_corners, np.zeros(4)]), np.column_stack([m_corners, np.full(4, m_top)])]
                                )
                            )
                            map_ids.append(bid)
                    if parts_json:
                        scene_buildings.append({"id": f"b{bid:04d}", "parts": parts_json})
                    bid += 1
    scene = {
        "name": name,
        "crs": "local metric frame, z up, ground at z=0",
        "level_of_detail": "LoD1",
        "buildings": scene_buildings,
    }
    return {"scene": scene, "map_solids": SolidSet(map_solids, map_ids), "true_solids": SolidSet(true_solids, true_ids)}


# --------------------------------------------------------------------------
# Segmentation-noise model
# --------------------------------------------------------------------------


def _blur(a: np.ndarray, sigma: float) -> np.ndarray:
    r = max(1, int(math.ceil(3.0 * sigma)))
    x = np.arange(-r, r + 1, dtype=np.float64)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= k.sum()
    h, w = a.shape
    p = np.pad(a, ((0, 0), (r, r)), mode="edge")
    out = np.zeros((h, w), dtype=np.float64)
    for i in range(2 * r + 1):
        out += k[i] * p[:, i : i + w]
    p = np.pad(out, ((r, r), (0, 0)), mode="edge")
    out2 = np.zeros((h, w), dtype=np.float64)
    for i in range(2 * r + 1):
        out2 += k[i] * p[i : i + h, :]
    return out2


def _phi(x: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 + np.tanh(0.7978845608 * (x + 0.044715 * x ** 3)))


def _smooth_field(rng: np.random.Generator, h: int, w: int, gh: int, gw: int) -> np.ndarray:
    g = rng.standard_normal((gh, gw)).astype(np.float32)
    img = Image.fromarray(g).resize((w, h), Image.Resampling.BILINEAR)
    f = np.asarray(img, dtype=np.float64)
    return (f - f.mean()) / (f.std() + 1e-6)


def _blob_polygon(cx: float, cy: float, a: float, b: float, ang: float, n: int = 20) -> list[tuple[float, float]]:
    t = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    x = a * np.cos(t)
    y = b * np.sin(t)
    c, s = math.cos(ang), math.sin(ang)
    return list(zip((cx + c * x - s * y).tolist(), (cy + s * x + c * y).tolist()))


def segment(coverage: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Imitate a building-segmentation network on the real silhouette."""
    h, w = coverage.shape
    sigma = rng.uniform(0.7, 1.5)
    soft = _blur(coverage.astype(np.float64), sigma)
    rough = _blur(rng.standard_normal((h, w)), 0.8)
    rough /= rough.std() + 1e-9
    soft = soft + rng.uniform(0.02, 0.07) * rough
    shift = rng.uniform(-0.6, 1.3) + rng.uniform(0.2, 1.0) * _smooth_field(rng, h, w, 4, 5)
    tau = np.clip(_phi(-shift / sigma), 0.04, 0.96)
    mask = soft > tau

    layer_fp = Image.new("L", (w, h), 0)
    draw_fp = ImageDraw.Draw(layer_fp)
    ground = np.flatnonzero(~mask.ravel())
    for _ in range(int(rng.poisson(2.0))):
        if ground.size == 0:
            break
        idx = int(ground[rng.integers(0, ground.size)])
        py, px = divmod(idx, w)
        a = rng.uniform(3.0, 16.0)
        draw_fp.polygon(_blob_polygon(px, py, a, a * rng.uniform(0.4, 1.0), rng.uniform(0.0, math.pi)), fill=255)
    layer_fn = Image.new("L", (w, h), 0)
    draw_fn = ImageDraw.Draw(layer_fn)
    built = np.flatnonzero(mask.ravel())
    for _ in range(int(rng.poisson(1.0))):
        if built.size == 0:
            break
        idx = int(built[rng.integers(0, built.size)])
        py, px = divmod(idx, w)
        a = rng.uniform(3.0, 12.0)
        draw_fn.polygon(_blob_polygon(px, py, a, a * rng.uniform(0.4, 1.0), rng.uniform(0.0, math.pi)), fill=255)
    mask = (mask | (np.asarray(layer_fp) > 127)) & ~(np.asarray(layer_fn) > 127)
    rate = rng.uniform(0.0, 0.003)
    mask ^= rng.random((h, w)) < rate
    return (mask.astype(np.uint8) * 255)


# --------------------------------------------------------------------------
# Queries and priors
# --------------------------------------------------------------------------


def _pose_dict(x, y, z, yaw, pitch, roll=0.0) -> dict:
    return {
        "x": float(x),
        "y": float(y),
        "z": float(z),
        "yaw_deg": float(wrap_deg(yaw)),
        "pitch_deg": float(pitch),
        "roll_deg": float(roll),
    }


def sample_pose(rng: np.random.Generator, city: dict, regime: dict) -> dict:
    lo_w, lo_h = IMG_W // 4, IMG_H // 4
    lo_f = FOCAL / 4.0
    fallback = None
    for _ in range(400):
        x, y = rng.uniform(-QUERY_REGION_HALF, QUERY_REGION_HALF, size=2)
        alt = rng.uniform(*regime["alt"])
        pitch = rng.uniform(*regime["pitch"])
        yaw = rng.uniform(-180.0, 180.0)
        pose = _pose_dict(x, y, alt, yaw, pitch)
        cov = float(city["map_solids"].render(pose, lo_w, lo_h, lo_f).mean())
        if 0.12 <= cov <= 0.60:
            return pose
        if fallback is None and 0.05 <= cov <= 0.75:
            fallback = pose
    if fallback is None:
        raise RuntimeError("could not sample a query pose with building coverage")
    return fallback


def make_prior(rng: np.random.Generator, gt: dict, regime: dict) -> dict:
    if regime["prior"] == "small":
        med, sd = regime["t_median"], regime["t_sd"]
        mag = float(np.clip(rng.normal(med, sd), med - 3 * sd, med + 3 * sd))
        az = rng.uniform(0.0, 2.0 * math.pi)
        el = rng.uniform(-0.35, 0.35)
        dx = mag * math.cos(el) * math.cos(az)
        dy = mag * math.cos(el) * math.sin(az)
        dz = mag * math.sin(el)
    else:
        dx, dy = rng.uniform(-regime["box_xy"], regime["box_xy"], size=2)
        dz = rng.uniform(-regime["box_z"], regime["box_z"])
    dyaw = rng.normal(0.0, regime["yaw_sd"])
    return _pose_dict(gt["x"] + dx, gt["y"] + dy, gt["z"] + dz, gt["yaw_deg"] + dyaw, gt["pitch_deg"], gt["roll_deg"])


def camera_dict() -> dict:
    return {
        "width": IMG_W,
        "height": IMG_H,
        "fx": FOCAL,
        "fy": FOCAL,
        "cx": IMG_W / 2.0,
        "cy": IMG_H / 2.0,
        "model": "pinhole; x right, y down, z forward; pixel (0,0) is the top-left corner",
    }


def make_query(rng: np.random.Generator, city: dict, regime: dict) -> tuple[dict, dict, np.ndarray]:
    gt = sample_pose(rng, city, regime)
    exclude = {int(b) for b in np.unique(city["true_solids"].building_ids) if rng.random() < 0.03}
    coverage = city["true_solids"].render(gt, IMG_W, IMG_H, FOCAL, supersample=SUPERSAMPLE, exclude_buildings=exclude)
    mask = segment(coverage, rng)
    prior = make_prior(rng, gt, regime)
    return gt, prior, mask


def build_split(spec: dict) -> dict:
    """Generate a split fully in memory.

    Returns {"settings": {name: {"setting": ..., "queries": [...], "masks": {id: uint8},
    "scenes": {scene_name: scene}}}, "gt": {query_id: pose}}.
    """
    seed = int(spec["seed"])
    settings = {
        name: {
            "setting": {
                "setting": name,
                "description": SETTING_DESCRIPTIONS[name],
                "prior_bound": dict(SETTING_BOUNDS[name]),
            },
            "queries": [],
            "masks": {},
            "scenes": {},
        }
        for name in SETTINGS
    }
    gt_all: dict[str, dict] = {}
    for ci in range(int(spec["cities"])):
        city_name = f"{spec['name']}_city{ci}"
        city = make_city(np.random.default_rng([seed, ci, 0]), city_name)
        for ri, setting in enumerate(SETTINGS):
            n = int(spec["per_city"].get(setting, 0))
            if n <= 0:
                continue
            rng = np.random.default_rng([seed, ci, 1 + ri])
            regime = REGIMES[setting]
            settings[setting]["scenes"][city_name] = city["scene"]
            for k in range(n):
                gt, prior, mask = make_query(rng, city, regime)
                qid = f"{spec['id_prefix']}{ci}{REGIME_CODE[setting]}{k:03d}"
                settings[setting]["queries"].append(
                    {
                        "id": qid,
                        "scene": f"scenes/{city_name}.json",
                        "mask": f"masks/{qid}.png",
                        "camera": camera_dict(),
                        "prior_pose": prior,
                    }
                )
                settings[setting]["masks"][qid] = mask
                gt_all[qid] = gt
    for name in SETTINGS:
        settings[name]["setting"]["num_queries"] = len(settings[name]["queries"])
    return {"settings": settings, "gt": gt_all}


def write_setting(directory: Path, setting: dict) -> None:
    """Write method inputs only (no ground truth)."""
    directory = Path(directory)
    (directory / "scenes").mkdir(parents=True, exist_ok=True)
    (directory / "masks").mkdir(parents=True, exist_ok=True)
    (directory / "setting.json").write_text(json.dumps(setting["setting"], indent=2, sort_keys=True), encoding="utf-8")
    (directory / "queries.json").write_text(json.dumps({"queries": setting["queries"]}, indent=1, sort_keys=True), encoding="utf-8")
    for name, scene in setting["scenes"].items():
        (directory / "scenes" / f"{name}.json").write_text(json.dumps(scene, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    for qid, mask in setting["masks"].items():
        Image.fromarray(mask).save(directory / "masks" / f"{qid}.png", optimize=True)


def write_split(out_dir: Path, spec: dict) -> None:
    out_dir = Path(out_dir)
    split = build_split(spec)
    for name, setting in split["settings"].items():
        write_setting(out_dir / name, setting)
    (out_dir / "ground_truth.json").write_text(
        json.dumps({"poses": split["gt"]}, indent=1, sort_keys=True), encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-train", type=Path, help="write the visible training split to this directory")
    args = parser.parse_args()
    if args.write_train:
        write_split(args.write_train, TRAIN_SPEC)
        print(f"wrote training split to {args.write_train}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
