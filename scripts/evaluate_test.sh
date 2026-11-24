#!/bin/bash
# Hidden-test evaluation. Runs with no arguments and scores every method on disk.
#
# eval/test/evaluate.py generates the hidden test cities and queries in memory,
# runs every localizer scripts/localize/*.sh on every test setting (inputs only;
# the answers never touch disk), recomputes all metrics from the returned poses,
# and writes scoring/scores_test.json. A localizer that fails anywhere gets the
# worst value of every metric in every experiment.
set -euo pipefail

cd /home/user

# Recover from an interrupted earlier run that left eval/test locked.
chmod u+rwx eval/test 2>/dev/null || true
rm -f scoring/scores_test.json
mkdir -p scoring

python eval/test/evaluate.py --output scoring/scores_test.json
