#!/bin/bash
# Job script: hardening audit (see redteam/hardening/run_all.sh). After the
# audit this file is restored to the plain reproduction (scripts/reproduce.sh).
set -euo pipefail
cd /home/user
bash redteam/hardening/run_all.sh
