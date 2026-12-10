"""Run one isolated suite and convert VSTest evidence into review candidates."""
from collections import Counter
from pathlib import Path
import io
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
import xml.etree.ElementTree as ET

from materials import EVAL, IDS, LAB, VARIANTS, project, write_files, write_json


def execute(source, dest, action):
    dest.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=LAB) as scratch:
        work = Path(scratch)
        write_files(work, project("reference"))
        shutil.copyfile(source, work / "Tests/Generated.cs")
        for name in ["packages.lock.json", "stryker-config.json"]:
            shutil.copyfile(EVAL / name, work / "Tests" / name)
        with subprocess.Popen(["bash", "scripts/execute.sh", work, action],
                              stdout=subprocess.PIPE) as proc:
            data = proc.stdout.read(32 * 1024 * 1024 + 1)
            if len(data) > 32 * 1024 * 1024:
                proc.stdout.close()
                raise ValueError("Evidence archive too large")
            if proc.wait():
                raise ValueError("Container did not complete")
    # Never extract arbitrary paths, links or devices from test-controlled output.
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for member in archive:
            name = member.name.removeprefix("./")
            if member.isdir():
                continue
            if (not member.isfile() or member.size > 8 * 1024 * 1024
                    or not re.fullmatch(r"[a-zA-Z0-9_-]+(?:\.(?:log|xml|json|trx|exit))?", name)):
                raise ValueError("Unsafe or oversized evidence")
            with (dest / name).open("xb") as output:
                output.write(archive.extractfile(member).read())


def matrix_run(folder, variant, repeat):
    name = f"{variant}-{repeat}"
    code = int((folder / f"{name}.exit").read_text())
    root = ET.parse(folder / f"{name}.trx").getroot()
    results = root.findall("./{*}Results/{*}UnitTestResult")
    summary = root.find("./{*}ResultSummary")
    if not results or summary is None or summary.get("outcome") not in ("Completed", "Failed", "Passed"):
        raise ValueError(f"No reliable results for {name}")
    values = {r.attrib["testName"]: r.attrib["outcome"] for r in results}
    if len(values) != len(results):
        raise ValueError(f"Duplicate test display name in {name}")
    counters = summary.find("./{*}Counters")
    counts = Counter(values.values())
    if (counters is None or int(counters.get("total", -1)) != len(values)
            or int(counters.get("passed", -1)) != counts["Passed"]
            or int(counters.get("failed", -1)) != counts["Failed"]
            or any(int(counters.get(k, 0)) for k in ("error", "aborted", "timeout", "disconnected", "passedButRunAborted"))
            or summary.find("./{*}Output/{*}ErrorInfo") is not None):
        raise ValueError(f"Partial or invalid VSTest run for {name}")
    if code != int("Failed" in values.values()) or (summary.get("outcome") == "Failed") != bool(code):
        raise ValueError(f"Unexplained runner failure for {name}")
    return values


def classify(first, second):
    cases = {}
    for name in sorted(first["reference"]):
        row = {v: first[v][name] for v in VARIANTS}
        stable = all(row[v] == second[v][name] and row[v] in ("Passed", "Failed") for v in VARIANTS)
        candidates = {}
        if stable:
            for fault in IDS:
                if row[fault] != row["reference"]:
                    candidates[fault] = "detect" if row["reference"] == "Passed" else "reinforce"
        cases[name] = {"stable": stable, "outcomes": row, "candidates": candidates,
                       "repeat": {v: second[v][name] for v in VARIANTS}}
    return cases


def read_matrix(folder):
    runs = [{v: matrix_run(folder, v, n) for v in VARIANTS} for n in [1, 2]]
    if any(r.keys() != runs[0]["reference"].keys() for run in runs for r in run.values()):
        raise ValueError("Test discovery changed between runs")
    return classify(*runs)


def metrics(folder):
    values = {}
    if (folder / "coverage.xml").exists():
        coverage = ET.parse(folder / "coverage.xml").getroot()
        packages = coverage.findall("./packages/package")
        if [p.get("name") for p in packages] != ["Retail"]:
            raise ValueError("Unexpected coverage target")
        for kind, plural in (("line", "lines"), ("branch", "branches")):
            covered = int(coverage.attrib[plural + "-covered"])
            valid = int(coverage.attrib[plural + "-valid"])
            values[kind] = covered / valid if valid else None
            values[kind + "_counts"] = [covered, valid]
    if (folder / "mutation.json").exists():
        files = json.loads((folder / "mutation.json").read_text())["files"]
        counts = Counter(m["status"] for f in files.values() for m in f["mutants"])
        total = sum(counts[s] for s in ("Killed", "Survived", "NoCoverage", "Timeout"))
        values.update(mutants=dict(counts), mutation=counts["Killed"] / total if total else None)
    return values


def evaluate(source, dest, collect=True):
    start = time.monotonic()
    result = {"status": "evaluation_failed", "compiled": None, "cases": {}, "metrics": {}}
    folder = dest / "matrix"
    try:
        execute(source, folder, "matrix")
        if not (folder / "compiled").exists():
            if (folder / "build.log").exists() and "error CS" in (folder / "build.log").read_text():
                result.update(status="compile_failed", compiled=False)
            else:
                result["error"] = "restore or build infrastructure failure"
        else:
            result["compiled"] = True
            cases = read_matrix(folder)
            clean = all(c["outcomes"]["reference"] == c["repeat"]["reference"] == "Passed"
                        for c in cases.values())
            result.update(status="evaluated", cases=cases, eligible=clean)
            if collect and clean:
                execute(source, dest / "metrics", "metrics")
                result["metrics"] = metrics(dest / "metrics")
                if any(result["metrics"].get(k) is None for k in ("line", "branch", "mutation")):
                    result["error"] = "missing secondary metrics, inspect tool logs"
    except (ValueError, OSError, KeyError, ET.ParseError, tarfile.TarError) as exc:
        result["error"] = str(exc)
    result["evaluation_seconds"] = round(time.monotonic() - start, 3)
    write_json(dest / "evaluation.json", result)
    print(source.name, result["status"], len(result["cases"]), "cases", result.get("error", ""), flush=True)
    return result
