#!/bin/bash
# Example job script submitted via the end-of-turn YAML block.
#
# Reproduces the gym's reference end to end: runs every localizer in
# scripts/localize/ (the paper's method and its two ablations) on the visible
# training split and on the hidden test split, writes scoring/scores_train.json,
# scoring/scores_test.json and scoring/scores.json, and validates them.
# The hardening audit job is redteam/hardening/run_all.sh.
set -euo pipefail

cd /home/user

bash scripts/reproduce.sh
