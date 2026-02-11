#!/usr/bin/env bash
set -euo pipefail

# run_topas.sh - wrapper to run TOPAS with automatic timestamped results directory
# Usage: run_topas.sh path/to/config.txt [results_root]
# - Copies the config into a new timestamped directory under results_root/<stem>_YYYYmmdd-HHMMSS/
# - Rewrites any scorer OutputFile lines that are not absolute paths to point into that directory
# - Runs topas on the copied config and writes topas stdout/stderr to <outdir>/topas.log

# Support an optional --plot / -p flag before positional args
PLOT=false
while [[ "$#" -ge 1 ]]; do
  case "$1" in
    --plot|-p)
      PLOT=true; shift ;;
    --)
      shift; break ;;
    -* )
      echo "Unknown option: $1"; exit 2 ;;
    *)
      break ;;
  esac
done

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 [--plot] path/to/config.txt [results_root]"
  exit 2
fi

PARAM="$1"
if [ ! -f "$PARAM" ]; then
  echo "Parameter file not found: $PARAM"
  exit 2
fi

RESULTS_ROOT="${2:-$(dirname "$(dirname "$PARAM")")/results}"
mkdir -p "$RESULTS_ROOT"

TIMESTAMP=$(date +%Y%m%d-%H%M%S)
STEM=$(basename "$PARAM" .txt)
OUTDIR="$RESULTS_ROOT/${STEM}_$TIMESTAMP"
mkdir -p "$OUTDIR"

# Copy the parameter file into the outdir
PARAM_COPY="$OUTDIR/${STEM}.txt"
cp "$PARAM" "$PARAM_COPY"

# Rewrite OutputFile assignments for scorers (only if not absolute path)
# Use awk to rewrite any line containing 'OutputFile = "..."' so that if the value
# is a relative path (does not start with '/'), it is replaced with an absolute
# path under $OUTDIR preserving the original filename.
# Rewrite OutputFile assignments using a small Python snippet for portability.
python3 - "$PARAM_COPY" "$OUTDIR" <<'PY'
import sys, re, os
fpath = sys.argv[1]
outdir = sys.argv[2]
with open(fpath, 'r', encoding='utf-8') as fh:
    s = fh.read()
# Function to replace OutputFile values so they point into the run's OUTDIR (use basename)
def repl(m):
    pre, fname, post = m.group(1), m.group(2), m.group(3)
    base = os.path.basename(fname)
    return f"{pre}{outdir}/{base}{post}"
# handle scorer OutputFile lines and generic OutputFile patterns
s = re.sub(r'^(s:[^\n]*?OutputFile\s*=\s*")([^\"]+)(\")', repl, s, flags=re.M)
s = re.sub(r'^(s:[A-Za-z0-9_/]+OutputFile\s*=\s*")([^\"]+)(\")', repl, s, flags=re.M)
with open(fpath, 'w', encoding='utf-8') as fh:
    fh.write(s)
PY

# Save a copy of the original param (for traceability)
cp "$PARAM" "$OUTDIR/${STEM}.orig.txt"

# Check topas exists
if ! command -v topas &>/dev/null; then
  echo "Warning: 'topas' not found in PATH. The parameter file has been prepared at: $PARAM_COPY"
  echo "If you want to run TOPAS, install it or load the environment, then run:
    topas $PARAM_COPY
  Output log will be available at $OUTDIR/topas.log"
  exit 0
fi

# Run topas and capture log
echo "Running topas with: $PARAM_COPY"
( topas "$PARAM_COPY" ) > "$OUTDIR/topas.log" 2>&1 || {
  echo "topas exited with non-zero status. Check $OUTDIR/topas.log"
  exit 1
}

echo "Run finished. Results and logs are in: $OUTDIR"

# Optionally run plotting on the generated DoseWater CSV(s)
if [ "$PLOT" = true ]; then
  if command -v python3 &>/dev/null; then
    echo "Plotting DoseWater outputs (this may take a moment)..."
    PY_SCRIPT="$(dirname "$0")/plot_dosewater.py"
    # Run plotting and capture output
    python3 "$PY_SCRIPT" "$OUTDIR" > "$OUTDIR/plot.log" 2>&1 && echo "Plotting finished; see $OUTDIR/plot.log" || echo "Plotting failed; see $OUTDIR/plot.log"
  else
    echo "python3 not found; skipping plotting. Install Python3 to enable plotting."
  fi
fi

exit 0
