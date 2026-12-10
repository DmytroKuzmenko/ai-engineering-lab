#!/usr/bin/env bash
# Runs in a disposable offline container. Only a bounded archive crosses back.
set -euo pipefail
exec 3>&1 1>&2
mkdir /work/out
cd /work
cp -r /input/{Tests,Retail} .
export MSBUILDDISABLENODEREUSE=1
cat > NuGet.Config <<'XML'
<configuration><packageSources><clear/><add key="local" value="/cache/packages" /></packageSources></configuration>
XML
finish() {
    tar -C /work/out -cf - . >&3
    exit 0
}
dotnet restore Tests --locked-mode -p:NuGetAudit=false > out/restore.log 2>&1 || finish
dotnet build Tests --no-restore -v:q > out/build.log 2>&1 || finish
touch out/compiled
if [[ "$1" == metrics ]]; then
    dotnet test Tests --no-build --collect:"XPlat Code Coverage" --results-directory /work/coverage > out/coverage.log 2>&1 &&
        cp coverage/*/coverage.cobertura.xml out/coverage.xml
    (
        cd Tests
        timeout -k 5 480 /cache/tools/dotnet-stryker > ../out/mutation.log 2>&1 &&
            cp StrykerOutput/*/reports/mutation-report.json ../out/mutation.json
    ) || true
    finish
fi

# Assembly substitution leaves the tests and their dependency graph unchanged.
names=(reference combined D{01..12})
for pass in 1 2; do
    for i in "${!names[@]}"; do
        if [[ $pass == 2 ]]; then i=$((13-i)); fi
        name=${names[i]}
        tag="$name-$pass"
        rm -rf /work/runner
        cp -r Tests/bin/Debug/net10.0 runner
        cp "/binaries/$name.dll" runner/Retail.dll
        code=0
        timeout -k 3 30 dotnet vstest runner/Tests.dll --ResultsDirectory:/work/out \
            "--Logger:trx;LogFileName=$tag.trx" > "out/$tag.log" 2>&1 || code=$?
        echo "$code" > "out/$tag.exit"
        if (( code > 1 )); then finish; fi
    done
done
finish
