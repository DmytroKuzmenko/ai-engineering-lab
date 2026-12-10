#!/usr/bin/env bash
# This container never executes model output. Only the CLI binary is mounted.
source scripts/environment.sh
binary="$PWD/.lab/cli/claude"
[[ -f "$binary" && ! -L "$binary" ]] || { echo "Run ./lab install-cli first" >&2; exit 1; }
echo "a2df1f41bb00250992926420d0063f89b127cb81abdd284dbefb80c50ff1d026  $binary" | sha256sum --check --status
common=(-i -v "$binary:/opt/claude:ro" --tmpfs /session:rw,size=64m,mode=1777 -w /session
    --env DISABLE_AUTOUPDATER=1 --env CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1)
options=(--bare -p --tools "" --no-session-persistence --strict-mcp-config --disable-slash-commands
    --setting-sources "" --output-format json --max-turns 1 --model "$2" --max-budget-usd "$3")
if [[ "$1" == check ]]; then
    docker run "${limits[@]}" "${common[@]}" --pull never --network none "$sdk" /opt/claude --version
    docker run "${limits[@]}" "${common[@]}" --pull never --network none "$sdk" timeout 30 /opt/claude "${options[@]}" <<< "Offline configuration check"
elif [[ "$1" == generate && "${LAB_AI_APPROVED:-}" == yes && -n "${ANTHROPIC_API_KEY:-}" ]]; then
    docker run "${limits[@]}" "${common[@]}" --env ANTHROPIC_API_KEY "$sdk" timeout -k 5 480 /opt/claude "${options[@]}"
else
    echo "Explicit approval and API authentication required" >&2
    exit 1
fi
