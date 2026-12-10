#!/usr/bin/env bash
# All mounts point inside this experiment. Run from its root.
set -euo pipefail
sdk=mcr.microsoft.com/dotnet/sdk@sha256:aff8e56307cc2389d1b07d60a2d9512402361d445be6e24630e1edf89ae50bcd
python=python@sha256:2d9aefe2fef018a7eb2c13064c89c71929800fd2e5dccdbf52ea5da5bb8d929a
limits=(--rm --cpus 3 --memory 6g --memory-swap 6g --pids-limit 384 --cap-drop ALL
    --security-opt no-new-privileges --user "$(id -u):$(id -g)" --read-only
    --tmpfs /tmp:rw,exec,size=2g,mode=1777 --env HOME=/tmp/home --env DOTNET_CLI_HOME=/tmp/home
    --env DOTNET_NOLOGO=1 --env DOTNET_CLI_TELEMETRY_OPTOUT=1 --env DOTNET_PROCESSOR_COUNT=3
    --env NUGET_PACKAGES=/cache/packages --env DOTNET_ROLL_FORWARD=Major)
