#!/usr/bin/env bash
source scripts/environment.sh
docker run "${limits[@]}" --pull never --network none -v "$PWD/.lab/build:/build" -w /build \
    -v "$PWD/.lab/cache:/cache:ro" "$sdk" bash -euc '
    mkdir binaries
    for name in reference combined D{01..12} surface; do
        dotnet build "$name/Retail" -p:NuGetAudit=false -p:RestoreSources=/cache/packages -v:q > "$name/build.log" ||
            { cat "$name/build.log"; exit 1; }
        cp "$name/Retail/bin/Debug/net10.0/Retail.dll" "binaries/$name.dll"
    done
    dotnet run --project Surface -p:NuGetAudit=false -p:RestoreSources=/cache/packages
    echo "Compiled reference, combined, 12 isolated variants and public stubs with matching APIs."
'
