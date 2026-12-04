#!/usr/bin/env bash
set -euo pipefail
TEAM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT=""; CONFIG=""; CANDIDATES=""; PHANTOM_DIR="${HOME}/material/data/phantoms"
KEEP=3; SNR=30; SEED=42; THREADS=2; FAT=none; DIRECTIONS=single; MOTION=flow; POCS=24; INTERPOLATION=kaiser; THRESHOLD=0.1; TE_MS=60
usage(){ cat <<'EOF'
Usage: bash run_pipeline.sh [options]
  --output DIR          New output directory (default: outputs/run_TIMESTAMP)
  --config JSON         Day 1 sequence configuration
  --candidates FILE     One-dimensional candidate b-value file (s/mm²)
  --keep N              Number of TADRED-selected measurements (default 3)
  --snr NUMBER          Optimisation simulation SNR (default 30)
  --seed N              Reproducible optimisation seed (default 42)
  --threads N           Optimisation CPU threads (default 2; Koma uses 1)
  --fat METHOD          none, chess, spir, spair, stir (default none)
  --directions MODE     single or six (default single)
  --motion MODE         flow or static (default flow)
  --phantom-dir DIR     Organiser phantom directory (default ~/material/data/phantoms)
  --pocs N              Partial-Fourier iterations (default 24)
  --interpolation MODE  kaiser or sinc (default kaiser)
  --te-ms NUMBER        Fixed TE in milliseconds (default 60)
  --mask-threshold F    Signal-mask threshold as fraction of b0 p99 (default .1)
  --help                Show this help
The default is a single-slice single-echo research demonstration. It produces
an apparent ADC and exploratory signal mask; it is not a clinical DTI/T2 or
placenta segmentation pipeline. Existing output directories are never reused.
EOF
}
while (($#)); do
 case "$1" in
  --help|-h) usage; exit 0;;
  --output|--config|--candidates|--keep|--snr|--seed|--threads|--fat|--directions|--motion|--phantom-dir|--pocs|--interpolation|--mask-threshold|--te-ms|--team)
   (($# >= 2)) || { echo "Missing value for $1" >&2; exit 2; }
   key="$1"; val="$2"; shift 2
   case "$key" in
    --output) OUTPUT="$val";; --config) CONFIG="$val";; --candidates) CANDIDATES="$val";;
    --keep) KEEP="$val";; --snr) SNR="$val";; --seed) SEED="$val";; --threads) THREADS="$val";;
    --fat) FAT="$val";; --directions) DIRECTIONS="$val";; --motion) MOTION="$val";;
    --phantom-dir) PHANTOM_DIR="$val";; --pocs) POCS="$val";; --interpolation) INTERPOLATION="$val";; --te-ms) TE_MS="$val";; --mask-threshold) THRESHOLD="$val";;
    --team) TEAM_DIR="$val";;
   esac;;
  *) echo "Unknown option: $1" >&2; usage >&2; exit 2;;
 esac
done
TEAM_DIR="$(cd "$TEAM_DIR" && pwd)"
# In the repository the helper scripts live under pipeline/; the --team option
# also permits testing an independent staged copy of these scripts.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -d "$SCRIPT_DIR/pipeline" ]]; then CODE="$SCRIPT_DIR/pipeline"; else CODE="$SCRIPT_DIR"; fi
CONFIG="${CONFIG:-$TEAM_DIR/day1/pulseq/configs/placenta_dti.json}"
OUTPUT="${OUTPUT:-$TEAM_DIR/outputs/run_$(date +%Y%m%d_%H%M%S)}"
[[ ! -e "$OUTPUT" ]] || { echo "Output already exists: $OUTPUT" >&2; exit 2; }
case "$DIRECTIONS" in single|six) ;; *) echo 'Invalid --directions' >&2; exit 2;; esac
case "$MOTION" in flow|static) ;; *) echo 'Invalid --motion' >&2; exit 2;; esac
case "$INTERPOLATION" in kaiser|sinc) ;; *) echo 'Invalid --interpolation' >&2; exit 2;; esac
case "$FAT" in none|chess|spir|spair|stir) ;; *) echo 'Invalid --fat' >&2; exit 2;; esac
[[ -f "$CONFIG" ]] || { echo "Missing config: $CONFIG" >&2; exit 2; }
for command in python julia; do command -v "$command" >/dev/null || { echo "Missing $command" >&2; exit 1; }; done
mkdir -p "$OUTPUT"; OUTPUT="$(cd "$OUTPUT" && pwd)"
mkdir -p "$OUTPUT/inputs"
for name in ivs.phantom outer.phantom; do
 if [[ -f "$PHANTOM_DIR/$name" ]]; then ln -s "$(cd "$PHANTOM_DIR" && pwd)/$name" "$OUTPUT/inputs/$name"
 else
  command -v curl >/dev/null || { echo 'curl required to download phantom' >&2; exit 1; }
  echo "Downloading $name from Zenodo"
  curl --fail --location --retry 3 --output "$OUTPUT/inputs/$name.part" "https://zenodo.org/records/24591782/files/$name?download=1"
  mv "$OUTPUT/inputs/$name.part" "$OUTPUT/inputs/$name"
 fi
done
export MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS="$THREADS"
opt=(python "$CODE/optimise.py" --out "$OUTPUT/01_optimisation" --keep "$KEEP" --snr "$SNR" --seed "$SEED" --threads "$THREADS")
if [[ -n "$CANDIDATES" ]]; then opt+=(--candidates "$CANDIDATES"); fi
printf '\n[1/5] Optimising b-values\n'; "${opt[@]}"
printf '\n[2/5] Compiling Pulseq sequences\n'
compile=(python "$CODE/compile.py" --team "$TEAM_DIR" --out "$OUTPUT/02_sequence" --config "$CONFIG" --bvals "$OUTPUT/01_optimisation/optimisation.json" --fat "$FAT" --directions "$DIRECTIONS")
compile+=(--te-ms "$TE_MS")
"${compile[@]}"
printf '\n[3/5] Simulating and reconstructing\n'; julia --startup-file=no "$CODE/simulate.jl" "$OUTPUT/03_raw" "$OUTPUT/02_sequence/sequence_list.tsv" "$OUTPUT/inputs" "$MOTION"
python "$CODE/reconstruct.py" --sequence "$OUTPUT/02_sequence" --raw "$OUTPUT/03_raw" --out "$OUTPUT/03_reconstruction" --pocs "$POCS" --interpolation "$INTERPOLATION"
printf '\n[4/5 and 5/5] Fitting ADC and analysing QC/mask\n'; python "$CODE/model_analysis.py" --sequence "$OUTPUT/02_sequence" --recon "$OUTPUT/03_reconstruction" --model "$OUTPUT/04_model" --analysis "$OUTPUT/05_analysis" --threshold "$THRESHOLD"
printf '\nGenerating intermediate plots\n'; python "$CODE/plot_intermediates.py" "$OUTPUT"
printf '\nPipeline finished: %s\n' "$OUTPUT"
