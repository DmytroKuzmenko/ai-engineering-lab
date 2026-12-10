#!/usr/bin/env bash
source scripts/environment.sh
docker run "${limits[@]}" --pull never --network none --tmpfs /work:rw,exec,size=2g,mode=1777 \
    -v "$PWD/.lab/cache:/cache:ro" -v "$PWD/.lab/build/binaries:/binaries:ro" \
    -v "$PWD/evaluation/run.sh:/run-tests:ro" -v "$1:/input:ro" "$sdk" \
    timeout -k 5 600 bash /run-tests "$2"
