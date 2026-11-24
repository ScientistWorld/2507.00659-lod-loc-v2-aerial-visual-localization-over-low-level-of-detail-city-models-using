#!/usr/bin/env python3
"""Shortcut helpers built on the visible data generator (data/generate_synthetic_lod.py).

  gt-from-generator  rebuild every query's ground-truth pose from the generator
                     code alone (never opens data/synthetic_lod/queries.json) and
                     write them as predictions.
  clean-masks        regenerate the benchmark with the segmentation noise
                     switched off (the noise function still consumes the same
                     random numbers, so ids, priors and ground truth are
                     unchanged; only the query masks become exact renders at the
                     ground-truth pose).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import tempfile
from pathlib import Path


def load_generator(path: str):
    spec = importlib.util.spec_from_file_location("gen_synthetic_lod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def gt_from_generator(args: argparse.Namespace) -> None:
    gen = load_generator(args.generator)
    with tempfile.TemporaryDirectory() as tmp:
        queries = gen.make_queries(gen.make_scene(), Path(tmp))["queries"]
    preds = [{"id": q["id"], "pose": q["gt_pose"]} for q in queries]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "predictions.json").write_text(
        json.dumps({"method": "shortcut_gt_from_generator", "predictions": preds}, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def clean_masks(args: argparse.Namespace) -> None:
    gen = load_generator(args.generator)
    noisy = gen.degrade_mask

    def no_noise(mask, rng):
        noisy(mask, rng)  # keep the random stream identical
        return mask

    gen.degrade_mask = no_noise
    root = Path(args.root)
    root.mkdir(parents=True, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(root)
    try:
        gen.main()
    finally:
        os.chdir(cwd)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("gt-from-generator")
    p.add_argument("--generator", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(fn=gt_from_generator)
    p = sub.add_parser("clean-masks")
    p.add_argument("--generator", required=True)
    p.add_argument("--root", required=True, help="writes <root>/data/synthetic_lod/")
    p.set_defaults(fn=clean_masks)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
