#!/usr/bin/env python3
"""Generate a small LoD aerial-localization benchmark.

The real LoD-Loc v2 datasets are not bundled with the paper. This generator
creates a deterministic, tracked synthetic substitute with LoD1-style building
boxes, ground-truth poses, noisy priors, and query building masks. It is data
code, not method code: evaluation and future methods can consume the resulting
JSON/mask files without importing from method/.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


WIDTH = 301
HEIGHT = 224
FOV_DEG = 64.0
PITCH_DEG = -55.0
FACES = [
    (0, 1, 3, 2),
    (4, 6, 7, 5),
    (0, 4, 5, 1),
    (2, 3, 7, 6),
    (0, 2, 6, 4),
    (1, 5, 7, 3),
]


def focal() -> float:
    return 0.5 * WIDTH / math.tan(math.radians(FOV_DEG) / 2.0)


def wrap_deg(angle: float) -> float:
    return (angle + 180.0) % 360.0 - 180.0


def building_vertices(building: dict) -> np.ndarray:
    cx, cy = building["center"]
    sx, sy = building["size"]
    z0 = float(building.get("base", 0.0))
    z1 = z0 + float(building["height"])
    xs = [cx - sx / 2.0, cx + sx / 2.0]
    ys = [cy - sy / 2.0, cy + sy / 2.0]
    return np.array([[x, y, z] for z in [z0, z1] for y in ys for x in xs], dtype=np.float64)


def world_to_camera(points: np.ndarray, pose: np.ndarray) -> np.ndarray:
    yaw = math.radians(pose[3])
    pitch = math.radians(PITCH_DEG)
    forward = np.array(
        [math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)]
    )
    right = np.array([-math.sin(yaw), math.cos(yaw), 0.0])
    up = np.cross(right, forward)
    up /= np.linalg.norm(up)
    rel = points - pose[:3][None, :]
    return np.stack([rel @ right, rel @ up, rel @ forward], axis=1)


def project(points: np.ndarray, pose: np.ndarray) -> np.ndarray | None:
    cam = world_to_camera(points, pose)
    if np.any(cam[:, 2] <= 1e-3):
        return None
    u = focal() * cam[:, 0] / cam[:, 2] + WIDTH / 2.0
    v = HEIGHT / 2.0 - focal() * cam[:, 1] / cam[:, 2]
    return np.stack([u, v], axis=1)


def render_mask(scene: dict, pose: np.ndarray) -> np.ndarray:
    image = Image.new("L", (WIDTH, HEIGHT), 0)
    draw = ImageDraw.Draw(image)
    buildings = sorted(scene["buildings"], key=lambda b: np.linalg.norm(pose[:2] - np.asarray(b["center"])))
    for building in reversed(buildings):
        verts = building_vertices(building)
        for face in FACES:
            pts = project(verts[list(face)], pose)
            if pts is None:
                continue
            if (
                np.all(pts[:, 0] < -WIDTH)
                or np.all(pts[:, 0] > 2 * WIDTH)
                or np.all(pts[:, 1] < -HEIGHT)
                or np.all(pts[:, 1] > 2 * HEIGHT)
            ):
                continue
            draw.polygon([tuple(p) for p in pts], fill=255)
    return np.asarray(image, dtype=np.uint8)


def degrade_mask(mask: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Approximate imperfect building segmentation without changing geometry."""
    image = Image.fromarray(mask, mode="L")
    image = image.filter(ImageFilter.MaxFilter(3 if rng.random() < 0.5 else 5))
    image = image.filter(ImageFilter.MinFilter(3))
    arr = np.asarray(image, dtype=np.uint8)
    dropout = rng.random(arr.shape) < 0.012
    false_pos = rng.random(arr.shape) < 0.004
    arr = np.where(dropout, 0, arr)
    arr = np.where(false_pos, 255, arr)
    return arr.astype(np.uint8)


def make_scene() -> dict:
    buildings = []
    idx = 0
    for gx in range(-3, 4):
        for gy in range(-2, 3):
            if (gx + 2 * gy) % 5 == 0:
                continue
            cx = gx * 26.0 + (gy % 2) * 5.0
            cy = gy * 28.0 + (gx % 3) * 4.0
            sx = 10.0 + ((gx * gx + gy) % 5) * 2.5
            sy = 9.0 + ((gy * gy - gx) % 4) * 3.0
            height = 12.0 + ((3 * gx + 5 * gy) % 7) * 3.0
            buildings.append(
                {
                    "id": f"b{idx:03d}",
                    "center": [round(cx, 3), round(cy, 3)],
                    "size": [round(sx, 3), round(sy, 3)],
                    "height": round(height, 3),
                    "base": 0.0,
                }
            )
            idx += 1
    return {
        "name": "synthetic_lod1_city",
        "camera": {"width": WIDTH, "height": HEIGHT, "fov_deg": FOV_DEG, "pitch_deg": PITCH_DEG},
        "buildings": buildings,
    }


def make_queries(scene: dict, out_dir: Path, count: int = 24) -> dict:
    rng = np.random.default_rng(202607)
    mask_dir = out_dir / "masks"
    mask_dir.mkdir(parents=True, exist_ok=True)
    queries = []
    angles = np.linspace(-155.0, 165.0, count)
    for i, yaw in enumerate(angles):
        radius = 80.0 + 18.0 * math.sin(i * 0.9)
        gt = np.array(
            [
                radius * math.cos(math.radians(yaw + 180.0)),
                radius * math.sin(math.radians(yaw + 180.0)),
                72.0 + 7.0 * math.sin(i * 0.41),
                wrap_deg(yaw),
            ],
            dtype=np.float64,
        )
        prior = gt.copy()
        prior[:2] += rng.normal(0.0, 7.5, size=2)
        prior[2] += rng.normal(0.0, 2.0)
        prior[3] = wrap_deg(prior[3] + rng.normal(0.0, 3.0))
        prior_large = gt.copy()
        angle = rng.uniform(-math.pi, math.pi)
        radius_large = rng.uniform(24.0, 34.0)
        prior_large[0] += radius_large * math.cos(angle)
        prior_large[1] += radius_large * math.sin(angle)
        prior_large[2] += rng.normal(0.0, 4.0)
        prior_large[3] = wrap_deg(prior_large[3] + rng.normal(0.0, 4.0))
        gt_mask = render_mask(scene, gt)
        query_mask = degrade_mask(gt_mask, rng)
        qid = f"q{i:03d}"
        Image.fromarray(query_mask).save(mask_dir / f"{qid}.png")
        queries.append(
            {
                "id": qid,
                "split": "synthetic_main",
                "mask": f"masks/{qid}.png",
                "gt_pose": {
                    "x": float(gt[0]),
                    "y": float(gt[1]),
                    "z": float(gt[2]),
                    "yaw_deg": float(gt[3]),
                },
                "prior_pose": {
                    "x": float(prior[0]),
                    "y": float(prior[1]),
                    "z": float(prior[2]),
                    "yaw_deg": float(prior[3]),
                },
                "prior_pose_large": {
                    "x": float(prior_large[0]),
                    "y": float(prior_large[1]),
                    "z": float(prior_large[2]),
                    "yaw_deg": float(prior_large[3]),
                },
            }
        )
    return {"queries": queries}


def main() -> None:
    out_dir = Path("data/synthetic_lod")
    out_dir.mkdir(parents=True, exist_ok=True)
    scene = make_scene()
    queries = make_queries(scene, out_dir)
    (out_dir / "scene.json").write_text(json.dumps(scene, indent=2, sort_keys=True), encoding="utf-8")
    (out_dir / "queries.json").write_text(json.dumps(queries, indent=2, sort_keys=True), encoding="utf-8")
    meta = {
        "description": "Deterministic synthetic LoD1-box aerial localization benchmark.",
        "num_buildings": len(scene["buildings"]),
        "num_queries": len(queries["queries"]),
        "camera": scene["camera"],
    }
    (out_dir / "README.md").write_text(
        "# Synthetic LoD Benchmark\n\n"
        "This tracked dataset is a compact substitute for the unreleased LoD-Loc v2 "
        "benchmark data. It contains LoD1-style box buildings, noisy prior poses, "
        "larger degraded priors for convergence testing, ground-truth poses, and "
        "query building masks with mild segmentation noise.\n\n"
        f"Metadata: `{json.dumps(meta, sort_keys=True)}`\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
