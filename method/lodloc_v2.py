#!/usr/bin/env python3
"""LoD-Loc v2 core algorithm on LoD box scenes.

This is not a learned pose regressor. It implements the paper's explicit
silhouette-alignment pipeline: render LoD building silhouettes for pose
hypotheses, rank by IoU with the query silhouette, and refine with weighted
multi-beam particle filtering over (x, y, z, yaw) while pitch/roll are fixed by
the prior.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageDraw


@dataclass(frozen=True)
class Camera:
    width: int = 301
    height: int = 224
    fov_deg: float = 64.0
    pitch_deg: float = -55.0

    @property
    def focal(self) -> float:
        return 0.5 * self.width / math.tan(math.radians(self.fov_deg) / 2.0)


def read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)


def pose_array(pose: dict | Iterable[float]) -> np.ndarray:
    if isinstance(pose, dict):
        return np.array([pose["x"], pose["y"], pose["z"], pose["yaw_deg"]], dtype=np.float64)
    return np.asarray(list(pose), dtype=np.float64)


def pose_dict(pose: np.ndarray) -> dict:
    return {
        "x": float(pose[0]),
        "y": float(pose[1]),
        "z": float(pose[2]),
        "yaw_deg": float(wrap_deg(pose[3])),
    }


def wrap_deg(angle: float) -> float:
    return (angle + 180.0) % 360.0 - 180.0


def yaw_error_deg(a: float, b: float) -> float:
    return abs(wrap_deg(a - b))


def building_vertices(building: dict) -> np.ndarray:
    cx, cy = building["center"]
    sx, sy = building["size"]
    z0 = float(building.get("base", 0.0))
    z1 = z0 + float(building["height"])
    xs = [cx - sx / 2.0, cx + sx / 2.0]
    ys = [cy - sy / 2.0, cy + sy / 2.0]
    return np.array([[x, y, z] for z in [z0, z1] for y in ys for x in xs], dtype=np.float64)


FACES = [
    (0, 1, 3, 2),
    (4, 6, 7, 5),
    (0, 4, 5, 1),
    (2, 3, 7, 6),
    (0, 2, 6, 4),
    (1, 5, 7, 3),
]


def world_to_camera(points: np.ndarray, pose: np.ndarray, camera: Camera) -> np.ndarray:
    yaw = math.radians(pose[3])
    pitch = math.radians(camera.pitch_deg)
    forward = np.array(
        [math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)]
    )
    right = np.array([-math.sin(yaw), math.cos(yaw), 0.0])
    up = np.cross(right, forward)
    up /= np.linalg.norm(up)
    rel = points - pose[:3][None, :]
    return np.stack([rel @ right, rel @ up, rel @ forward], axis=1)


def project(points: np.ndarray, pose: np.ndarray, camera: Camera) -> np.ndarray | None:
    cam = world_to_camera(points, pose, camera)
    if np.any(cam[:, 2] <= 1e-3):
        return None
    u = camera.focal * cam[:, 0] / cam[:, 2] + camera.width / 2.0
    v = camera.height / 2.0 - camera.focal * cam[:, 1] / cam[:, 2]
    return np.stack([u, v], axis=1)


def render_mask(scene: dict, pose: np.ndarray, camera: Camera) -> np.ndarray:
    image = Image.new("L", (camera.width, camera.height), 0)
    draw = ImageDraw.Draw(image)
    buildings = sorted(scene["buildings"], key=lambda b: np.linalg.norm(pose[:2] - np.asarray(b["center"])))
    for building in reversed(buildings):
        verts = building_vertices(building)
        for face in FACES:
            pts = project(verts[list(face)], pose, camera)
            if pts is None:
                continue
            if (
                np.all(pts[:, 0] < -camera.width)
                or np.all(pts[:, 0] > 2 * camera.width)
                or np.all(pts[:, 1] < -camera.height)
                or np.all(pts[:, 1] > 2 * camera.height)
            ):
                continue
            draw.polygon([tuple(p) for p in pts], fill=255)
    return np.asarray(image, dtype=np.uint8) > 127


def mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    return float(inter / union) if union else 0.0


def load_query_mask(query: dict, mask_dir: Path, scene: dict, camera: Camera) -> np.ndarray:
    mask_path = query.get("mask")
    if not mask_path:
        raise ValueError(f"Query {query.get('id', '<unknown>')} does not provide a silhouette mask")
    path = Path(mask_path)
    if not path.is_absolute():
        path = mask_dir / path
    if not path.exists():
        raise FileNotFoundError(f"Missing query silhouette mask for {query.get('id', '<unknown>')}: {path}")
    img = Image.open(path).convert("L").resize((camera.width, camera.height))
    return np.asarray(img, dtype=np.uint8) > 127


def sample_axis(center: float, radius: float, count: int) -> np.ndarray:
    if count <= 1:
        return np.array([center], dtype=np.float64)
    return np.linspace(center - radius / 2.0, center + radius / 2.0, count, dtype=np.float64)


def coarse_select(
    scene: dict,
    query_mask: np.ndarray,
    prior: np.ndarray,
    camera: Camera,
    ranges: np.ndarray,
    counts: np.ndarray,
) -> tuple[np.ndarray, float]:
    axes = [sample_axis(prior[i], ranges[i], int(counts[i])) for i in range(4)]
    best_pose = prior.copy()
    best_score = -1.0
    for x in axes[0]:
        for y in axes[1]:
            for z in axes[2]:
                for yaw in axes[3]:
                    pose = np.array([x, y, z, yaw], dtype=np.float64)
                    score = mask_iou(query_mask, render_mask(scene, pose, camera))
                    if score > best_score:
                        best_pose = pose
                        best_score = score
    return best_pose, best_score


def particle_refine(
    scene: dict,
    query_mask: np.ndarray,
    start: np.ndarray,
    camera: Camera,
    iterations: int = 40,
    beams: int = 2,
    candidates: int = 52,
    trans_sigma: float = 1.5,
    yaw_delta_deg: float = 2.0,
    gamma: float = 0.3,
    seed: int = 0,
) -> tuple[np.ndarray, float]:
    """Refine pose with weighted particles and independent beams.

    The paper models candidate poses as particles with sampling weights derived
    from silhouette alignment. This compact implementation keeps the same
    computation: perturb particles in translation/yaw, score each by IoU,
    convert scores to normalized weights, resample beam states, and preserve
    the current elite particle to avoid losing the best hypothesis.
    """
    rng = np.random.default_rng(seed)
    beam_poses = np.repeat(start[None, :], beams, axis=0)
    beam_scores = np.array([mask_iou(query_mask, render_mask(scene, p, camera)) for p in beam_poses])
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
        scores = np.array([mask_iou(query_mask, render_mask(scene, p, camera)) for p in proposal_array])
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

    final_scores = np.array([mask_iou(query_mask, render_mask(scene, p, camera)) for p in beam_poses])
    final_idx = int(np.argmax(final_scores))
    if float(final_scores[final_idx]) > best_score:
        best_score = float(final_scores[final_idx])
        best_pose = beam_poses[final_idx].copy()
    return best_pose, best_score


def run(args: argparse.Namespace) -> None:
    scene = read_json(Path(args.scene))
    queries = read_json(Path(args.queries))["queries"]
    coarse_camera = Camera(width=args.width, height=args.height, fov_deg=args.fov_deg, pitch_deg=args.pitch_deg)
    fine_camera = Camera(
        width=args.fine_width,
        height=args.fine_height,
        fov_deg=args.fov_deg,
        pitch_deg=args.pitch_deg,
    )
    out_dir = Path(args.output_dir)
    mask_out = out_dir / "masks"
    mask_out.mkdir(parents=True, exist_ok=True)
    predictions = []
    ranges = np.array([args.range_xy, args.range_xy, args.range_z, args.range_yaw], dtype=np.float64)
    counts = np.array([args.count_xy, args.count_xy, args.count_z, args.count_yaw], dtype=np.int64)

    for idx, query in enumerate(queries):
        qid = query["id"]
        prior = pose_array(query[args.prior_field])
        coarse_query_mask = load_query_mask(query, Path(args.mask_dir), scene, coarse_camera)
        fine_query_mask = load_query_mask(query, Path(args.mask_dir), scene, fine_camera)
        start_pose = prior
        coarse_score = mask_iou(coarse_query_mask, render_mask(scene, prior, coarse_camera))
        if args.variant != "no_select":
            start_pose, coarse_score = coarse_select(scene, coarse_query_mask, prior, coarse_camera, ranges, counts)
        final_pose = start_pose
        final_score = coarse_score
        if args.variant != "no_refine":
            final_pose, final_score = particle_refine(
                scene,
                fine_query_mask,
                start_pose,
                fine_camera,
                iterations=args.iterations,
                beams=args.beams,
                candidates=args.candidates,
                trans_sigma=args.trans_sigma,
                yaw_delta_deg=args.yaw_delta_deg,
                gamma=args.gamma,
                seed=args.seed + idx,
            )
        pred_mask = render_mask(scene, final_pose, fine_camera)
        mask_path = mask_out / f"{qid}.png"
        Image.fromarray((pred_mask.astype(np.uint8) * 255)).save(mask_path)
        predictions.append(
            {
                "id": qid,
                "pose": pose_dict(final_pose),
                "coarse_pose": pose_dict(start_pose),
                "alignment_iou": final_score,
                "coarse_iou": coarse_score,
                "pred_mask": str(mask_path.relative_to(out_dir)),
            }
        )

    write_json(
        out_dir / "predictions.json",
        {"method": f"lodloc_v2_{args.variant}", "variant": args.variant, "predictions": predictions},
    )


def build_argparser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scene", default="data/synthetic_lod/scene.json")
    parser.add_argument("--queries", default="data/synthetic_lod/queries.json")
    parser.add_argument("--mask-dir", default="data/synthetic_lod")
    parser.add_argument("--output-dir", default="outputs/lodloc_v2")
    parser.add_argument("--variant", choices=["full", "no_select", "no_refine"], default="full")
    parser.add_argument("--prior-field", default="prior_pose")
    parser.add_argument("--width", type=int, default=301)
    parser.add_argument("--height", type=int, default=224)
    parser.add_argument("--fine-width", type=int, default=602)
    parser.add_argument("--fine-height", type=int, default=448)
    parser.add_argument("--fov-deg", type=float, default=64.0)
    parser.add_argument("--pitch-deg", type=float, default=-55.0)
    parser.add_argument("--range-xy", type=float, default=40.0)
    parser.add_argument("--range-z", type=float, default=12.0)
    parser.add_argument("--range-yaw", type=float, default=12.0)
    parser.add_argument("--count-xy", type=int, default=5)
    parser.add_argument("--count-z", type=int, default=3)
    parser.add_argument("--count-yaw", type=int, default=5)
    parser.add_argument("--iterations", type=int, default=40)
    parser.add_argument("--beams", type=int, default=2)
    parser.add_argument("--candidates", type=int, default=52)
    parser.add_argument("--trans-sigma", type=float, default=1.5)
    parser.add_argument("--yaw-delta-deg", type=float, default=2.0)
    parser.add_argument("--gamma", type=float, default=0.3)
    parser.add_argument("--seed", type=int, default=7)
    return parser


if __name__ == "__main__":
    run(build_argparser().parse_args())
