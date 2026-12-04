#!/usr/bin/env bash
set -euo pipefail
team_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
mode=simulate
args=()
while (($#)); do
 case "$1" in
  --mode) [[ $# -ge 2 ]] || { echo 'Missing value after --mode' >&2; exit 2; }; mode=$2; shift 2;;
  --help|-h) cat <<'EOF'
Usage: bash run_pipeline.sh [--mode simulate|replay] [options]
  simulate (default): optimise, compile, run KomaMRI, reconstruct and analyse.
  replay: package and analyse the two saved b=0/500 simulations.
For simulate options: bash pipeline/run_simulated.sh --help
For replay options: python phantom_pipeline.py --help
EOF
  exit 0;;
  *) args+=("$1"); shift;;
 esac
done
case "$mode" in
 simulate) exec bash "$team_dir/pipeline/run_simulated.sh" "${args[@]}";;
 replay) exec "${PYTHON:-python3}" -B "$team_dir/phantom_pipeline.py" "${args[@]}";;
 *) echo "Unknown mode: $mode (choose simulate or replay)" >&2; exit 2;;
esac
