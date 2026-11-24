#!/bin/bash
# Temporary job script for the redteam audit (restored from git afterwards).
set -euo pipefail
cd /home/user
bash redteam/run_all.sh
