#!/usr/bin/env bash
source scripts/environment.sh
mkdir -p .lab/cli
docker run "${limits[@]}" -v "$PWD/.lab/cli:/cli" "$sdk" bash -euc '
    cd /cli
    curl -fsSL --retry 2 https://downloads.claude.ai/claude-code-releases/2.1.332/linux-x64/claude -o download
    echo "a2df1f41bb00250992926420d0063f89b127cb81abdd284dbefb80c50ff1d026  download" | sha256sum -c -
    chmod 755 download
    mv download claude
'
