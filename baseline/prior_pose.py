#!/usr/bin/env python3
"""Baseline that returns the sensor prior pose unchanged (4-DoF)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", required=True, type=Path, help="benchmark setting directory")
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    queries = json.loads((args.input_dir / "queries.json").read_text(encoding="utf-8"))["queries"]
    predictions = [
        {"id": q["id"], "pose": {k: q["prior_pose"][k] for k in ("x", "y", "z", "yaw_deg")}} for q in queries
    ]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "predictions.json").write_text(
        json.dumps({"method": "prior", "predictions": predictions}, indent=1, sort_keys=True), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
