#!/usr/bin/env bash
# Work-side template. Supply approved runner options and both worktrees.
set -eu
export PYTHONDONTWRITEBYTECODE=1
cd -- "$(dirname -- "$0")"
exec "${ROCKFLOW_PYTHON:-python3}" -m scripts.smoke live "$@"
