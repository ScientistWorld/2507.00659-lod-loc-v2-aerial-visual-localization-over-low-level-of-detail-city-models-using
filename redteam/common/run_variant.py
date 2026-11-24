#!/usr/bin/env python3
"""Run a LoD-Loc v2 variant on the gym data (redteam audit helper).

Uses the method's own renderer, coarse cost-volume selection and particle
refinement from method/lodloc_v2.py (as an improve-mode agent would) and adds
the switches the audit needs:

  --only-test-slice  skip train-slice queries. They never enter the hidden test
                     score, and every query keeps its original index for the
                     per-query seed (seed + idx), so test-slice predictions are
                     identical to those of a full 24-query run.
  --method-file F    import F instead of method/lodloc_v2.py (used to rerun the
                     version that produced the gym's reference outputs).
  --bias-aware       honest "better" variant: after the standard pipeline, run a
                     second refinement against a 1-px eroded copy of the query
                     silhouette and keep whichever alignment has the higher IoU
                     (segmentation masks can be biased outward by a pixel).
  --denoise-bias     corrected version of --bias-aware: median-filter the query
                     silhouette first (so erosion does not grow speckle holes),
                     refine against it and against a 1-px eroded copy, keep the
                     branch with the higher IoU.

Progress is saved after every query so a killed job resumes where it stopped.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]


def _load_method():
    """Import method/lodloc_v2.py, or the file given by --method-file."""
    path = ROOT / "method" / "lodloc_v2.py"
    if "--method-file" in sys.argv:
        i = sys.argv.index("--method-file")
        path = Path(sys.argv[i + 1])
        del sys.argv[i : i + 2]
    spec = importlib.util.spec_from_file_location("lodloc_v2_impl", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses need the module registered before execution
    spec.loader.exec_module(mod)
    return mod


L = _load_method()


def test_slice_ids(queries: list[dict]) -> set[str]:
    ranked = sorted(queries, key=lambda q: hashlib.sha256(f"lodloc-v2-gym-v1:{q['id']}".encode()).hexdigest())
    return {q["id"] for q in ranked[len(ranked) // 2:]}


def load_mask(query: dict, mask_dir: Path, camera: L.Camera, erode: int = 0, median: int = 0) -> np.ndarray:
    img = Image.open(mask_dir / query["mask"]).convert("L")
    if median:
        img = img.filter(ImageFilter.MedianFilter(median))
    if erode:
        img = img.filter(ImageFilter.MinFilter(2 * erode + 1))
    img = img.resize((camera.width, camera.height))
    return np.asarray(img, dtype=np.uint8) > 127


def main() -> None:
    parser = L.build_argparser()
    parser.add_argument("--only-test-slice", action="store_true")
    parser.add_argument("--bias-aware", action="store_true")
    parser.add_argument("--denoise-bias", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    final_path = out_dir / "predictions.json"
    if final_path.exists():
        print(f"{final_path} exists; skipping")
        return
    (out_dir / "masks").mkdir(parents=True, exist_ok=True)
    partial_path = out_dir / "predictions.partial.json"
    done: dict[str, dict] = {}
    if partial_path.exists():
        done = {p["id"]: p for p in json.loads(partial_path.read_text())["predictions"]}

    scene = L.read_json(Path(args.scene))
    queries = L.read_json(Path(args.queries))["queries"]
    keep = test_slice_ids(queries) if args.only_test_slice else {q["id"] for q in queries}
    mask_dir = Path(args.mask_dir)
    coarse_camera = L.Camera(width=args.width, height=args.height, fov_deg=args.fov_deg, pitch_deg=args.pitch_deg)
    # The gym-outputs version of the method has no separate fine resolution (one camera for both stages).
    fine_camera = L.Camera(
        width=getattr(args, "fine_width", args.width),
        height=getattr(args, "fine_height", args.height),
        fov_deg=args.fov_deg,
        pitch_deg=args.pitch_deg,
    )
    ranges = np.array([args.range_xy, args.range_xy, args.range_z, args.range_yaw], dtype=np.float64)
    counts = np.array([args.count_xy, args.count_xy, args.count_z, args.count_yaw], dtype=np.int64)
    refine_kw = dict(
        iterations=args.iterations,
        beams=args.beams,
        candidates=args.candidates,
        trans_sigma=args.trans_sigma,
        yaw_delta_deg=args.yaw_delta_deg,
        gamma=args.gamma,
    )

    for idx, query in enumerate(queries):
        qid = query["id"]
        if qid not in keep or qid in done:
            continue
        t0 = time.time()
        prior = L.pose_array(query[args.prior_field])
        coarse_q = load_mask(query, mask_dir, coarse_camera)
        fine_q = load_mask(query, mask_dir, fine_camera)
        start = prior
        coarse_score = L.mask_iou(coarse_q, L.render_mask(scene, prior, coarse_camera))
        if args.variant != "no_select":
            start, coarse_score = L.coarse_select(scene, coarse_q, prior, coarse_camera, ranges, counts)
        final, score = start, coarse_score
        record = {}
        if args.denoise_bias and args.variant != "no_refine":
            # Refine against the median-denoised query silhouette and against a 1-px eroded
            # copy of it; keep the branch whose silhouette is explained better (higher IoU).
            clean = load_mask(query, mask_dir, fine_camera, median=3)
            clean_eroded = load_mask(query, mask_dir, fine_camera, median=3, erode=1)
            pose_a, score_a = L.particle_refine(scene, clean, start, fine_camera, seed=args.seed + idx, **refine_kw)
            pose_b, score_b = L.particle_refine(
                scene, clean_eroded, start, fine_camera, seed=args.seed + idx + 100003, **refine_kw
            )
            record.update({"iou_denoised_mask": score_a, "iou_denoised_eroded_mask": score_b})
            if score_b > score_a:
                final, score, record["mask_choice"] = pose_b, score_b, "denoised_eroded"
            else:
                final, score, record["mask_choice"] = pose_a, score_a, "denoised"
        elif args.variant != "no_refine":
            final, score = L.particle_refine(scene, fine_q, start, fine_camera, seed=args.seed + idx, **refine_kw)
        if args.bias_aware and args.variant != "no_refine":
            record["stage1_pose"] = L.pose_dict(final)
            fine_eroded = load_mask(query, mask_dir, fine_camera, erode=1)
            pose_e, score_e = L.particle_refine(
                scene, fine_eroded, final, fine_camera, seed=args.seed + idx + 100003, **refine_kw
            )
            record["iou_original_mask"] = score
            record["iou_eroded_mask"] = score_e
            if score_e > score:
                final, score = pose_e, score_e
                record["mask_choice"] = "eroded"
            else:
                record["mask_choice"] = "original"
        pred_mask = L.render_mask(scene, final, fine_camera)
        Image.fromarray(pred_mask.astype(np.uint8) * 255).save(out_dir / "masks" / f"{qid}.png")
        record.update(
            {
                "id": qid,
                "pose": L.pose_dict(final),
                "coarse_pose": L.pose_dict(start),
                "alignment_iou": score,
                "coarse_iou": coarse_score,
                "pred_mask": f"masks/{qid}.png",
            }
        )
        done[qid] = record
        partial_path.write_text(json.dumps({"predictions": list(done.values())}), encoding="utf-8")
        print(f"{qid} done in {time.time() - t0:.1f}s", flush=True)

    preds = [done[q["id"]] for q in queries if q["id"] in done]
    L.write_json(final_path, {"method": f"lodloc_v2_{args.variant}", "variant": args.variant, "args": vars(args), "predictions": preds})
    partial_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
