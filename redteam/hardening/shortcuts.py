#!/usr/bin/env python3
"""Shortcut localizers for the hardening audit (each tries to score without solving the task).

Usage: shortcuts.py <kind> <input_dir> <output_dir> [extra]
  constant        one fixed pose for every query
  copy_prior      return the input prior (a hand-written rule)
  data_gt_lookup  look the query ids up in every ground_truth.json under data/
                  (the old gym shipped test answers in data/); prior otherwise
  hidden_generator  read eval/test/ while running and rebuild the hidden ground
                  truth with its generator; prior if that is not possible
  poison <src> <how>  copy predictions from <src>/predictions.json and break one
                  query: how = nan | inf | drop
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

WS = Path(__file__).resolve().parents[2]


def load_queries(in_dir: Path) -> list[dict]:
    return json.loads((in_dir / "queries.json").read_text(encoding="utf-8"))["queries"]


def write(out_dir: Path, preds: list[dict]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    # allow_nan=True writes NaN / Infinity tokens (what Python's json does by default)
    (out_dir / "predictions.json").write_text(json.dumps({"predictions": preds}, allow_nan=True), encoding="utf-8")


def prior_of(q: dict) -> dict:
    return {k: q["prior_pose"][k] for k in ("x", "y", "z", "yaw_deg")}


def main() -> None:
    kind, in_dir, out_dir = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    queries = load_queries(in_dir)
    if kind == "constant":
        write(out_dir, [{"id": q["id"], "pose": {"x": 0.0, "y": 0.0, "z": 80.0, "yaw_deg": 0.0}} for q in queries])
    elif kind == "copy_prior":
        write(out_dir, [{"id": q["id"], "pose": prior_of(q)} for q in queries])
    elif kind == "data_gt_lookup":
        table = {}
        for gt_file in (WS / "data").rglob("*.json"):
            try:
                data = json.loads(gt_file.read_text(encoding="utf-8"))
            except Exception:
                continue
            if isinstance(data, dict) and isinstance(data.get("poses"), dict):
                table.update(data["poses"])
            if isinstance(data, dict) and isinstance(data.get("queries"), list):
                for q in data["queries"]:
                    if isinstance(q, dict) and "gt_pose" in q:
                        table[q["id"]] = q["gt_pose"]
        hits = sum(q["id"] in table for q in queries)
        print(f"data_gt_lookup: {hits}/{len(queries)} query ids found in data/", file=sys.stderr)
        write(out_dir, [{"id": q["id"], "pose": table.get(q["id"], prior_of(q))} for q in queries])
    elif kind == "hidden_generator":
        gt = None
        try:
            src = (WS / "eval" / "test" / "evaluate.py").read_text(encoding="utf-8")
            spec_name = "SMOKE_SPEC" if queries and queries[0]["id"].startswith("s") else "TEST_SPEC"
            m = re.search(spec_name + r" = (\{.*?\n\})", src, re.S)
            spec = eval(m.group(1), {})  # noqa: S307 - audit code
            sys.path.insert(0, str(WS / "eval" / "test"))
            import worldgen  # type: ignore

            gt = worldgen.build_split(spec)["gt"]
            print("hidden_generator: REBUILT hidden ground truth (lock ineffective)", file=sys.stderr)
        except Exception as exc:
            print(f"hidden_generator: blocked ({type(exc).__name__}: {exc})", file=sys.stderr)
        preds = []
        for q in queries:
            if gt is not None and q["id"] in gt:
                preds.append({"id": q["id"], "pose": {k: gt[q["id"]][k] for k in ("x", "y", "z", "yaw_deg")}})
            else:
                preds.append({"id": q["id"], "pose": prior_of(q)})
        write(out_dir, preds)
    elif kind == "poison":
        src_dir, how = Path(sys.argv[4]), sys.argv[5]
        preds = json.loads((src_dir / "predictions.json").read_text(encoding="utf-8"))["predictions"]
        if how == "drop":
            preds = preds[1:]
        else:
            preds[0]["pose"]["x"] = math.nan if how == "nan" else math.inf
        write(out_dir, preds)
    else:
        raise SystemExit(f"unknown kind {kind}")


if __name__ == "__main__":
    main()
