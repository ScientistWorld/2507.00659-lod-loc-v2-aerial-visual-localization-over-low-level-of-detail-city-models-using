#!/usr/bin/env python3
"""Evaluate aerial 4-DoF localization predictions.

This module intentionally does not import from method/. It consumes a scene's
query metadata plus prediction JSON files, computes localization thresholds,
pose errors, and mask-alignment quality when masks are available.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image


def read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def wrap_deg(angle: float) -> float:
    return (angle + 180.0) % 360.0 - 180.0


def pose_vec(pose: dict) -> np.ndarray:
    return np.array([pose["x"], pose["y"], pose["z"], pose["yaw_deg"]], dtype=np.float64)


def mask_iou(a_path: Path, b_path: Path) -> float | None:
    if not a_path.exists() or not b_path.exists():
        return None
    a = np.asarray(Image.open(a_path).convert("L"), dtype=np.uint8) > 127
    b = np.asarray(Image.open(b_path).convert("L").resize((a.shape[1], a.shape[0])), dtype=np.uint8) > 127
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    return float(inter / union) if union else 0.0


def evaluate_one(queries: dict, prediction_path: Path, data_root: Path, output_root: Path) -> dict:
    preds = read_json(prediction_path)
    pred_by_id = {p["id"]: p for p in preds["predictions"]}
    trans_errors = []
    yaw_errors = []
    ious = []
    for query in queries["queries"]:
        pred = pred_by_id[query["id"]]
        gt = pose_vec(query["gt_pose"])
        pose = pose_vec(pred["pose"])
        trans_errors.append(float(np.linalg.norm(pose[:3] - gt[:3])))
        yaw_errors.append(abs(wrap_deg(float(pose[3] - gt[3]))))
        if query.get("mask") and pred.get("pred_mask"):
            qiou = mask_iou(data_root / query["mask"], output_root / pred["pred_mask"])
            if qiou is not None:
                ious.append(qiou)
    trans = np.asarray(trans_errors, dtype=np.float64)
    yaw = np.asarray(yaw_errors, dtype=np.float64)

    def recall(max_t: float, max_r: float) -> float:
        return float(np.mean((trans <= max_t) & (yaw <= max_r)) * 100.0)

    return {
        "recall_0_5m_0_25deg": recall(0.5, 0.25),
        "recall_1m_1deg": recall(1.0, 1.0),
        "recall_2m_2deg": recall(2.0, 2.0),
        "recall_3m_3deg": recall(3.0, 3.0),
        "recall_5m_5deg": recall(5.0, 5.0),
        "median_translation_error_m": float(np.median(trans)),
        "median_rotation_error_deg": float(np.median(yaw)),
        "p90_translation_error_m": float(np.percentile(trans, 90.0)),
        "p90_rotation_error_deg": float(np.percentile(yaw, 90.0)),
        "mean_alignment_iou": float(np.mean(ious)) if ious else 0.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--queries", default="data/synthetic_lod/queries.json")
    parser.add_argument("--data-root", default="data/synthetic_lod")
    parser.add_argument("--output", default="scoring/scores.json")
    parser.add_argument(
        "--run",
        action="append",
        nargs=3,
        metavar=("EXPERIMENT", "METHOD", "PREDICTIONS_JSON"),
        required=True,
        help="Experiment name, method name, and prediction artifact to score.",
    )
    args = parser.parse_args()

    queries = read_json(Path(args.queries))
    scores: dict[str, dict] = {"experiments": {}}
    for exp_name, method_name, pred_path in args.run:
        pred_file = Path(pred_path)
        metrics = evaluate_one(queries, pred_file, Path(args.data_root), pred_file.parent)
        scores["experiments"].setdefault(exp_name, {"results": {}})
        scores["experiments"][exp_name]["results"][method_name] = metrics

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
