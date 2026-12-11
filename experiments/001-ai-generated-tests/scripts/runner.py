"""Experiment-local orchestration. Only Docker runs builds, tests and analysis."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from materials import ARMS, LAB, ROOT, build_tree, bundle, digest, schedule, write_json
from evaluate import evaluate
from validate import acceptance, controls, require, review_rows, verify_isolation

MODEL = "claude-sonnet-5-5"
CLI = "2.1.332"
BUDGET = "1.00"
RUNS = LAB / "runs"
STAMP = LAB / "validated.json"


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_text())


def fingerprint():
    paths = [ROOT / "lab"]
    for directory in ("scripts", "src", "evaluation", "controls", "specifications", "prompts",
                      "adapters", "analysis", "protocol"):
        paths.extend(p for p in (ROOT / directory).rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts)
    return digest(json.dumps({str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in sorted(paths)}).encode())


def build():
    build_tree()
    subprocess.run(["bash", "scripts/build.sh"], check=True)


def analyze(source, dest, control=False):
    # A reproducible, minimal snapshot excludes the raw responses and test binaries.
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        data = Path(tmp)
        for folder in sorted(source.iterdir()):
            if folder.is_dir():
                target = data / folder.name
                target.mkdir()
                for name in ("run.json", "review.json", "evaluation.json"):
                    shutil.copyfile(folder / name, target / name)
        dest.mkdir(exist_ok=True, parents=True)
        subprocess.run(["bash", "scripts/analyze.sh", data, dest] + (["--controls"] if control else []), check=True)
        print("Reports:", dest.relative_to(ROOT))


def validate():
    STAMP.unlink(missing_ok=True)
    before = fingerprint()
    subprocess.run(["bash", "scripts/checks.sh"], check=True)
    verify_isolation()
    build()
    acceptance()
    controls()
    report = LAB / "control-report"
    if report.exists():
        shutil.rmtree(report)
    analyze(LAB / "controls", report, True)
    stats = read(report / "summary.json")
    require(stats["A"]["attempted"]["measures"]["reinforcing_cases"]["mean"] == 1 and
            stats["A"]["evaluable"]["pooled_invalid_rate"] == .25 and
            stats["B"]["attempted"]["measures"]["detected"]["mean"] == 2 and
            stats["C"]["attempted"]["compile_rate"] == 0 and stats["C"]["evaluable"]["n"] == 0 and
            stats["D"]["attempted"]["green_before_fix"] == 1,
            "Incorrect control analysis")
    for fmt in ("svg", "png"):
        files = list(report.glob("*." + fmt))
        require(len(files) == 6 and all(f.stat().st_size > 1000 for f in files), "Missing chart")
    require(fingerprint() == before, "Protocol changed during validation")
    write_json(STAMP, {"fingerprint": before, "validated_utc": now()})
    print("Offline validation passed. No AI calls.")


def check_cli():
    proc = subprocess.run(["bash", "adapters/claude.sh", "check", MODEL, BUDGET],
                          capture_output=True, text=True)
    version, _, payload = proc.stdout.partition("\n")
    require(version == CLI + " (Claude Code)" and payload and proc.returncode == 1,
            "Check the pinned CLI installation and flags")
    result = json.loads(payload)
    require(result.get("is_error") and "not logged in" in result.get("result", "").lower()
            and result.get("duration_api_ms") == 0, "Unexpected offline authentication response")
    print("Pinned Claude Code flags accepted, isolated without credentials or network.")


def extract_source(text):
    match = re.fullmatch(r"\s*```(?:csharp|cs|c#)?[ \t]*\r?\n(.*?)\r?\n```\s*", text, re.S | re.I)
    return match[1] if match else text


def attempt(dest, slot, study):
    dest.mkdir(parents=True, exist_ok=False)
    arm = slot[0]
    inputs = dest / "inputs"
    shutil.copytree(LAB / "inputs" / arm, inputs)
    prompt, hashes = bundle(inputs, arm)
    (dest / "prompt.txt").write_text(prompt)
    meta = dict(study, id=slot, condition=arm, started_utc=now(), inputs=hashes, prompt_sha256=digest(prompt.encode()),
                state="started", actual_usd=None, estimated_usd=None, usage=None)
    write_json(dest / "run.json", meta)
    start = time.monotonic()
    proc = subprocess.run(["bash", "adapters/claude.sh", "generate", MODEL, BUDGET],
                          env={**os.environ, "LAB_AI_APPROVED": "yes"}, capture_output=True, input=prompt.encode())
    (dest / "response.json").write_bytes(proc.stdout)
    (dest / "stderr.log").write_bytes(proc.stderr)
    meta.update(seconds=round(time.monotonic() - start, 3), ended_utc=now(), exit_code=proc.returncode,
                state="generation_failed", response_sha256=digest(proc.stdout))
    try:
        envelope = json.loads(proc.stdout)
        meta.update(usage=envelope.get("usage"), observed_models=list(envelope.get("modelUsage") or {}),
                    estimated_usd=envelope.get("total_cost_usd"), stop_reason=envelope.get("stop_reason"))
        if (proc.returncode == 0 and not envelope.get("is_error") and envelope.get("subtype") == "success"
                and isinstance(envelope.get("result"), str) and envelope["result"].strip()):
            generated = extract_source(envelope["result"]).encode()
            (dest / "Generated.cs").write_bytes(generated)
            meta.update(state="generated", source_sha256=digest(generated))
    except (ValueError, AttributeError, TypeError):
        pass
    if meta.get("observed_models") and meta["observed_models"] != [MODEL]:
        meta["state"] = "model_mismatch"
        write_json(dest / "run.json", meta)
        raise RuntimeError("Unexpected model reported. Inspect run before continuing.")
    write_json(dest / "run.json", meta)
    if meta["state"] != "generated":
        write_json(dest / "evaluation.json", dict(status="generation_failed", compiled=None, cases={}, metrics={}))
        write_json(dest / "review.json", [])
        raise RuntimeError(f"Generation failed at {slot}. Inspect preserved evidence before continuing.")
    print(slot, "saved", flush=True)


def verify_saved_run(meta, slot):
    require(meta["id"] == slot and meta["condition"] == slot[0]
            and meta["model"] == MODEL and meta["cli"] == CLI
            and meta["state"] in ("generated", "generation_failed")
            and (not meta.get("observed_models") or meta["observed_models"] == [MODEL]),
            f"Incompatible generation metadata at {slot}")


def generate(args):
    require(args.approve_api and os.environ.get("ANTHROPIC_API_KEY"),
            "Requires owner approval, --approve-api and ANTHROPIC_API_KEY")
    require(STAMP.is_file() and read(STAMP)["fingerprint"] == fingerprint(), "Run ./lab validate first")
    check_cli()
    verify_isolation()
    study = dict(kind="claude", agent="Claude Code", cli=CLI, model=MODEL, billing="api",
                 settings={"max_budget_usd": BUDGET, "max_turns": 1, "tools": [], "bare": True,
                           "feedback": "none", "session_persistence": False, "timeout_seconds": 480},
                 fingerprint=fingerprint(), sdk=os.environ["LAB_SDK"], analysis_image=os.environ["LAB_PYTHON"],
                 commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                 docker=subprocess.check_output(["docker", "version", "--format", "{{.Server.Version}}"], text=True).strip())
    if args.target in list(ARMS):
        attempt(LAB / "pilots" / (args.target + "0"), args.target + "0", study)
        return
    for slot in schedule():
        dest = RUNS / slot
        if dest.exists():
            previous = read(dest / "run.json")
            verify_saved_run(previous, slot)
            require(all(previous[k] == v for k, v in study.items()), f"Changed study at {slot}")
            continue
        attempt(dest, slot, study)
        if args.target == "next":
            break


def evaluate_saved(target):
    pilot = target in list(ARMS)
    folders = [LAB / "pilots" / (target + "0")] if pilot else sorted(RUNS.iterdir())
    for folder in folders:
        require(pilot or folder.name in schedule(), "Invalid primary slot")
        verify_saved_run(read(folder / "run.json"), folder.name)
    evaluate_folders(folders)


def evaluate_folders(folders):
    pending = [p for p in folders if not (p / "evaluation.json").exists()]
    if pending:
        build()
    for folder in pending:
        meta = read(folder / "run.json")
        require(meta["fingerprint"] == fingerprint() and meta["state"] == "generated", "Incompatible run")
        source = folder / "Generated.cs"
        require(meta["source_sha256"] == digest(source.read_bytes()), "Generated file changed")
        # Preserve incomplete evidence if an evaluation process was interrupted.
        if (folder / "matrix").exists() or (folder / "metrics").exists():
            partial = Path(tempfile.mkdtemp(prefix="interrupted-", dir=folder))
            for name in ("matrix", "metrics"):
                if (folder / name).exists():
                    (folder / name).rename(partial / name)
        result = evaluate(source, folder)
        if result.get("error"):
            print("Inspect evidence before interpreting this run.")
    for folder in folders:
        review = folder / "review.json"
        if not review.exists():
            write_json(review, review_rows(read(folder / "evaluation.json")["cases"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", default="help", choices=[
        "help", "prepare", "build", "acceptance", "controls", "validate", "check-cli",
        "generate", "evaluate", "report", "charts", "reproduce"])
    parser.add_argument("target", nargs="?", help="generate: next, all or pilot arm A–D. reproduce: snapshot directory")
    parser.add_argument("--approve-api", action="store_true")
    args = parser.parse_args()
    if args.command == "help":
        parser.print_help()
        print("Also: doctor, restore, manual --help, install-cli")
    elif args.command == "prepare":
        verify_isolation()
        print(" ".join(schedule()))
    elif args.command in ("build", "acceptance", "controls"):
        build()
        if args.command == "acceptance":
            acceptance()
        if args.command == "controls":
            controls()
            analyze(LAB / "controls", LAB / "control-report", True)
    elif args.command == "validate":
        validate()
    elif args.command == "check-cli":
        check_cli()
    elif args.command == "generate":
        require(args.target in ["next", "all", *ARMS], "Choose next, all or A–D")
        generate(args)
    elif args.command == "evaluate":
        require(args.target in [None, "all", *ARMS], "Choose all or A–D")
        evaluate_saved(args.target)
    elif args.command in ("report", "charts"):
        analyze(RUNS, LAB / "report")
    elif args.command == "reproduce":
        source = Path(args.target or "").resolve()
        require(source.is_relative_to(ROOT / "results") and source.is_dir(), "Use a results/ snapshot directory")
        destination = LAB / "reproduced"
        folders = sorted(p for p in source.iterdir() if p.is_dir())
        if folders:
            meta = read(folders[0] / "run.json")
            if meta["kind"] == "manual":
                identity = [meta[k] for k in ("agent", "model", "effort", "cli", "commit", "fingerprint")]
                destination = destination / "manual" / digest(json.dumps(identity).encode())
        analyze(source, destination)


if __name__ == "__main__":
    main()
