#!/bin/bash
# Download all data and models needed for this environment.
#
# Run on a node with internet access BEFORE building the container
# or submitting compute jobs.
#
# This script should be idempotent — safe to run multiple times.
# It should skip files that already exist.
#
# Update the storage estimate below as you add downloads.
#
# Estimated total download size: 0 GB
# Estimated disk usage after extraction: <1 MB
#
# No external files are required for this scaled reproduction. The synthetic
# benchmark is first-party data tracked in git; this script verifies that a
# fresh clone contains the files the method and evaluator read.

set -euo pipefail

cd /home/user

required_files=(
  data/synthetic_lod/scene.json
  data/synthetic_lod/queries.json
  data/synthetic_lod/masks/q000.png
  data/synthetic_lod/masks/q023.png
)

for path in "${required_files[@]}"; do
  if [ ! -f "$path" ]; then
    echo "Missing tracked synthetic benchmark file: $path" >&2
    exit 1
  fi
done

mask_count=$(find data/synthetic_lod/masks -maxdepth 1 -type f -name 'q*.png' | wc -l)
if [ "$mask_count" -ne 24 ]; then
  echo "Expected 24 tracked synthetic masks, found $mask_count" >&2
  exit 1
fi

echo "No external downloads required; tracked synthetic benchmark is present."
