#!/usr/bin/env python3
"""Held-out test-slice evaluator for the LoD localization gym.

This evaluator consumes the same method prediction artifacts as the visible
train slice, but scores the complementary held-out query IDs. It does not
import from method/ or eval/train/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


SLICE = "test"
SPLIT_SEED = "lodloc-v2-gym-v1"
MAIN_EXPERIMENT = "uavd4l_lodv2_low_lod"
ROBUSTNESS_EXPERIMENT = "convergence_large_prior_error"
ABLATION_EXPERIMENT = "component_ablation"

KNOWN_RUNS = (
    (MAIN_EXPERIMENT, "prior", "outputs/prior/predictions.json"),
    (ROBUSTNESS_EXPERIMENT, "prior", "outputs/prior_large/predictions.json"),
    (MAIN_EXPERIMENT, "lodloc_v2_full", "outputs/lodloc_v2_full/predictions.json"),
    (ABLATION_EXPERIMENT, "lodloc_v2_full", "outputs/lodloc_v2_full/predictions.json"),
    (ROBUSTNESS_EXPERIMENT, "lodloc_v2_full", "outputs/lodloc_v2_large_prior/predictions.json"),
    (ABLATION_EXPERIMENT, "lodloc_v2_no_refine", "outputs/lodloc_v2_no_refine/predictions.json"),
    (ABLATION_EXPERIMENT, "lodloc_v2_no_select", "outputs/lodloc_v2_no_select/predictions.json"),
)


def read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def wrap_deg(angle: float) -> float:
    return (angle + 180.0) % 360.0 - 180.0


def pose_vec(pose: dict) -> np.ndarray:
    return np.array([pose["x"], pose["y"], pose["z"], pose["yaw_deg"]], dtype=np.float64)


def split_rank(query_id: str) -> str:
    digest = hashlib.sha256(f"{SPLIT_SEED}:{query_id}".encode("utf-8")).hexdigest()
    return digest


def select_queries(queries: list[dict]) -> list[dict]:
    ranked = sorted(queries, key=lambda q: split_rank(q["id"]))
    midpoint = len(ranked) // 2
    selected_ids = {q["id"] for q in ranked[midpoint:]}
    return [q for q in queries if q["id"] in selected_ids]


def mask_iou(a_path: Path, b_path: Path) -> float | None:
    if not a_path.exists() or not b_path.exists():
        return None
    a = np.asarray(Image.open(a_path).convert("L"), dtype=np.uint8) > 127
    b = np.asarray(Image.open(b_path).convert("L").resize((a.shape[1], a.shape[0])), dtype=np.uint8) > 127
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    return float(inter / union) if union else 0.0


def evaluate_one(queries: list[dict], prediction_path: Path, data_root: Path, output_root: Path) -> dict:
    preds = read_json(prediction_path)
    pred_by_id = {p["id"]: p for p in preds["predictions"]}
    trans_errors = []
    yaw_errors = []
    ious = []
    for query in queries:
        if query["id"] not in pred_by_id:
            raise KeyError(f"{prediction_path} is missing prediction for query {query['id']}")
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
        "p90_translation_error_m": float(np.percentile(trans, 90)),
        "p90_rotation_error_deg": float(np.percentile(yaw, 90)),
        "mean_alignment_iou": float(np.mean(ious)) if ious else 0.0,
    }


def normalized_large_prior_method(output_name: str) -> str:
    if output_name == "prior_large":
        return "prior"
    if output_name.endswith("_large_prior"):
        return output_name[: -len("_large_prior")]
    return output_name


def discover_runs(outputs_root: Path) -> list[tuple[str, str, Path]]:
    runs: list[tuple[str, str, Path]] = []
    claimed: set[Path] = set()
    for exp_name, method_name, rel_path in KNOWN_RUNS:
        pred_path = Path(rel_path)
        if pred_path.exists():
            runs.append((exp_name, method_name, pred_path))
            claimed.add(pred_path.resolve())

    for pred_path in sorted(outputs_root.glob("*/predictions.json")):
        if pred_path.resolve() in claimed:
            continue
        output_name = pred_path.parent.name
        if output_name == "prior_large" or output_name.endswith("_large_prior"):
            runs.append((ROBUSTNESS_EXPERIMENT, normalized_large_prior_method(output_name), pred_path))
        else:
            runs.append((MAIN_EXPERIMENT, output_name, pred_path))
            runs.append((ABLATION_EXPERIMENT, output_name, pred_path))
    return runs


def train_entries(train_scores: dict) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    for exp_name, exp_data in train_scores.get("experiments", {}).items():
        results = exp_data.get("results", {})
        for method_name in results:
            if not method_name.startswith("_"):
                entries.append((exp_name, method_name))
    return entries


def manifest_lookup(train_scores: dict) -> dict[tuple[str, str], Path]:
    lookup: dict[tuple[str, str], Path] = {}
    for item in train_scores.get("_meta", {}).get("run_manifest", []):
        try:
            key = (item["experiment"], item["method"])
            lookup[key] = Path(item["prediction_path"])
        except KeyError:
            continue
    return lookup


def runs_from_train_scores(train_scores_path: Path, outputs_root: Path) -> list[tuple[str, str, Path]]:
    train_scores = read_json(train_scores_path)
    entries = train_entries(train_scores)
    if not entries:
        raise ValueError(f"{train_scores_path} contains no train experiment results")

    by_manifest = manifest_lookup(train_scores)
    by_discovery = {(exp, method): path for exp, method, path in discover_runs(outputs_root)}
    runs: list[tuple[str, str, Path]] = []
    missing: list[str] = []
    for exp_name, method_name in entries:
        key = (exp_name, method_name)
        pred_path = by_manifest.get(key) or by_discovery.get(key)
        if pred_path is None or not pred_path.exists():
            missing.append(f"{exp_name}.{method_name}")
            continue
        runs.append((exp_name, method_name, pred_path))
    if missing:
        joined = ", ".join(missing)
        raise FileNotFoundError(f"Could not resolve prediction artifacts for train-scored methods: {joined}")
    return runs


def serializable_path(path: Path) -> str:
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--queries", default="data/synthetic_lod/queries.json")
    parser.add_argument("--data-root", default="data/synthetic_lod")
    parser.add_argument("--outputs-root", default="outputs")
    parser.add_argument("--train-scores", default="scoring/scores_train.json")
    parser.add_argument("--output", default="scoring/scores_test.json")
    args = parser.parse_args()

    all_queries = read_json(Path(args.queries))["queries"]
    queries = select_queries(all_queries)
    if not queries:
        raise ValueError("test slice selected no queries")

    train_scores_path = Path(args.train_scores)
    if train_scores_path.exists():
        runs = runs_from_train_scores(train_scores_path, Path(args.outputs_root))
        source = serializable_path(train_scores_path)
    else:
        runs = discover_runs(Path(args.outputs_root))
        source = None
    if not runs:
        raise FileNotFoundError(f"No prediction files found under {args.outputs_root}/")

    scores: dict[str, dict] = {
        "_meta": {
            "slice": SLICE,
            "split_style": "deterministic_sha256_half_split_by_query_id",
            "split_seed": SPLIT_SEED,
            "num_queries": len(queries),
            "source_train_scores": source,
            "run_manifest": [
                {
                    "experiment": exp_name,
                    "method": method_name,
                    "prediction_path": serializable_path(pred_path),
                }
                for exp_name, method_name, pred_path in runs
            ],
        },
        "experiments": {},
    }
    for exp_name, method_name, pred_path in runs:
        metrics = evaluate_one(queries, pred_path, Path(args.data_root), pred_path.parent)
        scores["experiments"].setdefault(exp_name, {"results": {}})
        scores["experiments"][exp_name]["results"][method_name] = metrics

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scores, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
