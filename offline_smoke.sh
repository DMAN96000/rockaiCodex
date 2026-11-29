#!/usr/bin/env bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
cd -- "$(dirname -- "$0")"
exec "${ROCKFLOW_PYTHON:-python3}" -m scripts.smoke offline "$@"
