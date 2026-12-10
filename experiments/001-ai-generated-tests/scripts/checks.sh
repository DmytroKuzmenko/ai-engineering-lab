#!/usr/bin/env bash
source scripts/environment.sh
docker run "${limits[@]}" --pull never --network none --env PYTHONPATH=/analysis \
    -v "$PWD/scripts:/scripts:ro" -v "$PWD/analysis:/analysis:ro" \
    -v "$PWD/evaluation/defects.json:/evaluation/defects.json:ro" "$python" python -B /scripts/checks.py
