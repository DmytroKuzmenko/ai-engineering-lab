#!/usr/bin/env bash
source scripts/environment.sh
mkdir -p .lab/cli
docker run "${limits[@]}" -v "$PWD/.lab/cli:/cli" "$sdk" bash -euc '
    cd /tmp
    curl -fsSL --retry 2 https://registry.npmjs.org/@openai/codex/-/codex-0.177.1-linux-x64.tgz -o client.tgz
    test "$(openssl dgst -sha512 -binary client.tgz | openssl base64 -A)" = "Mc+UOWLJuphmX1b19+VbfEF1nGslYIhrI5Rpn69LRFDmadZiC3GyfcV76y7VbT/7mh8/Kvkz9RRvtkceho5VGQ=="
    tar -xOzf client.tgz package/vendor/x86_64-unknown-linux-musl/bin/codex > /cli/codex.download
    echo "601d7a778446c76f8d1df3521d5a72b4a302fd758785f07d533e6ae185230b40  /cli/codex.download" | sha256sum -c -
    chmod 755 /cli/codex.download
    mv /cli/codex.download /cli/codex
'
