#!/usr/bin/env bash
source scripts/environment.sh
data=$1
out=$2
shift 2
mkdir -p "$out"
docker run "${limits[@]}" --pull never --network none --env PYTHONPATH=/cache/python --env OPENBLAS_NUM_THREADS=1 \
    --env MPLCONFIGDIR=/tmp/matplotlib -v "$PWD/.lab/cache:/cache:ro" -v "$PWD/analysis:/analysis:ro" \
    -v "$data:/data:ro" -v "$out:/out" "$python" python -B /analysis/report.py "$@"
