#!/usr/bin/env bash
source scripts/environment.sh
mkdir -p .lab/{seed/{Retail,Tests},cache}
cp src/Retail/Retail.csproj .lab/seed/Retail/
cp evaluation/Tests.csproj .lab/seed/Tests/
if [[ -f evaluation/packages.lock.json ]]; then cp evaluation/packages.lock.json .lab/seed/Tests/; fi
docker run "${limits[@]}" -v "$PWD/.lab/seed:/seed" -v "$PWD/.lab/cache:/cache" -w /seed "$sdk" bash -euc '
    args=()
    if [[ -f Tests/packages.lock.json ]]; then args+=(--locked-mode); fi
    dotnet restore Tests "${args[@]}" -p:NuGetAudit=false
    if [[ ! -x /cache/tools/dotnet-stryker ]]; then dotnet tool install dotnet-stryker --version 5.2.0 --tool-path /cache/tools; fi
    dotnet tool list --tool-path /cache/tools
'
docker run "${limits[@]}" -v "$PWD/analysis/requirements.txt:/requirements.txt:ro" -v "$PWD/.lab/cache:/cache" "$python" \
    python -m pip install --no-cache-dir --disable-pip-version-check --only-binary=:all: --target /cache/python --upgrade -r /requirements.txt
