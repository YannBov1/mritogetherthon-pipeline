#!/usr/bin/env bash
set -euo pipefail

team_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec "${PYTHON:-python3}" -B "$team_dir/phantom_pipeline.py" "$@"
