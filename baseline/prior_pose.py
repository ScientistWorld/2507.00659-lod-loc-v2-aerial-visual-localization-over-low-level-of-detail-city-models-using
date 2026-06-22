#!/usr/bin/env python3
"""Baseline that returns the sensor prior pose unchanged."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--queries", default="data/synthetic_lod/queries.json")
    parser.add_argument("--output-dir", default="outputs/prior")
    parser.add_argument("--prior-field", default="prior_pose")
    args = parser.parse_args()

    queries = json.loads(Path(args.queries).read_text(encoding="utf-8"))["queries"]
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    predictions = [{"id": q["id"], "pose": q[args.prior_field]} for q in queries]
    (out_dir / "predictions.json").write_text(
        json.dumps({"method": "prior", "predictions": predictions}, indent=2, sort_keys=True),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
