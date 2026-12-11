#!/usr/bin/env bash
source scripts/environment.sh
docker run "${limits[@]}" --pull never --network none --env PYTHONPATH=/analysis \
    -v "$PWD/scripts:/scripts:ro" -v "$PWD/analysis:/analysis:ro" \
    -v "$PWD/evaluation/defects.json:/evaluation/defects.json:ro" \
    -v "$PWD/evaluation/Tests.csproj:/evaluation/Tests.csproj:ro" \
    -v "$PWD/src:/src:ro" -v "$PWD/prompts:/prompts:ro" \
    -v "$PWD/specifications:/specifications:ro" -v "$PWD/controls:/controls:ro" \
    --env LAB_SDK="$sdk" --env LAB_PYTHON="$python" \
    "$python" python -B -m unittest discover -s /scripts -p '*checks.py'
