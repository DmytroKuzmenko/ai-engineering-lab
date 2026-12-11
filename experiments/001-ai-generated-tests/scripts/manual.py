"""Human-operated subscription studies. Only a typed 'open' starts an empty TTY."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import interactive
from materials import ARMS, LAB, bundle, digest, material, schedule, write_files, write_json
from runner import STAMP, analyze, evaluate_folders, extract_source, fingerprint, now, read
from validate import require

FINAL = {"generated", "generation_failed"}
LIMIT = 1024 * 1024


def save(path, obj):
    # Commit transitions only after their dependent files have been written.
    temporary = path.with_suffix(".new")
    write_json(temporary, obj)
    temporary.replace(path)


def safe_bytes(path):
    if path.resolve() != path or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f"Expected one regular, unlinked file at {path}")
    if path.stat().st_size > LIMIT:
        raise ValueError("The response exceeds the 1 MiB import limit. Preserve it for review.")
    return path.read_bytes()


def input_check(folder, meta):
    prompt, hashes = bundle(folder / "inputs", meta["condition"])
    if (hashes != meta["inputs"] or prompt.encode() != safe_bytes(folder / "prompt.txt")
            or digest(prompt.encode()) != meta["prompt_sha256"]):
        raise ValueError(f"Prompt or input changed for {folder.name}")
    return prompt


def inbox(folder):
    dest = folder / "inbox"
    require(dest.resolve() == dest and dest.is_dir(), "Invalid inbox")
    files = list(dest.iterdir())
    if not files:
        return None
    require(files == [dest / "response.txt"], "Inbox permits exactly one file named response.txt")
    return safe_bytes(files[0])


def source_bytes(raw):
    source = extract_source(raw.decode("utf-8")).encode("utf-8")
    require(source.strip(), "Empty source. Recover the original reply or record a no-code outcome.")
    return source


def capture_reply(folder):
    print("Paste the entire assistant reply, including fences and prose. Finish with Ctrl+D on an empty line.",
          flush=True)
    # Keep bytes already received if the terminal disconnects mid-transfer.
    with (folder / "inbox/response.txt").open("xb") as output:
        while chunk := sys.stdin.buffer.read1(65536):
            output.write(chunk)
            output.flush()
            require(output.tell() <= LIMIT, "Oversized reply. Preserve it for review. The slot remains open.")
    return safe_bytes(folder / "inbox/response.txt")


def confirm_transfer(raw, failed):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return None
    if raw is None:
        choices = {"missing": "record failure without a reply"}
    else:
        print(f"Captured {len(raw)} bytes · SHA-256 {digest(raw)}")
        print(f"First bytes {raw[:64]!r}\nLast bytes  {raw[-64:]!r}")
        if failed:
            choices = {"complete": "entire reply", "partial": "incomplete evidence"}
        else:
            choices = {"complete": "entire reply with C# (including invalid code)",
                       "no-code": "entire refusal or reply without code"}
    options = ", ".join(f"'{word}' for {meaning}" for word, meaning in choices.items())
    answer = input(f"Check the transfer. Type {options}, or Enter to pause > ")
    return answer if answer in choices else None


class Study:
    def __init__(self, agent, directory, revision, signature):
        self.agent = agent
        self.profile = interactive.PROFILES[agent]
        p = self.profile
        self.base = directory / agent / p["model"] / p["effort"] / p["cli"]
        self.runs = self.base / "runs"
        require(self.runs.resolve() == self.runs, "Symlink in study path")
        self.identity = dict(p, kind="manual", billing="subscription", fingerprint=signature,
                             commit=revision, sdk=os.environ["LAB_SDK"], analysis_image=os.environ["LAB_PYTHON"],
                             settings=dict(mode="manual", effort=p["effort"], turns=1, feedback="none",
                                           image=interactive.IMAGE, options=interactive.options(agent)))
        self.order = schedule()

    def records(self):
        if not self.runs.exists():
            return []
        slots = {p.name for p in self.runs.iterdir()}
        require(slots == set(self.order[:len(slots)]), "Missing or out-of-order slots. Inspect the archive.")
        rows = []
        for slot in self.order[:len(slots)]:
            folder = self.runs / slot
            meta = json.loads(safe_bytes(folder / "run.json"))
            require(meta["id"] == slot and meta["condition"] == slot[0], f"Wrong run ID at {slot}")
            require(meta["state"] in FINAL | {"prepared", "opened", "exited"}, f"Invalid state at {slot}")
            require(not rows or rows[-1]["state"] in FINAL, "Earlier attempt remains incomplete")
            rows.append(meta)
        return rows

    def audit(self, *, allow_current_damage=False):
        rows = self.records()
        for meta in rows:
            slot = meta["id"]
            folder = self.runs / slot
            require(all(meta.get(k) == v for k, v in self.identity.items()),
                    f"Study settings or revision changed at {slot}. Use the frozen checkout.")
            if allow_current_damage and meta["state"] not in FINAL:
                continue
            if meta["state"] != "generation_failed" or not meta.get("input_damage"):
                input_check(folder, meta)
            raw = inbox(folder)
            if meta["state"] in FINAL:
                require((digest(raw) if raw is not None else None) == meta["response_sha256"],
                        f"Archived response changed at {slot}")
            if meta["state"] == "generated":
                require(meta["observed_models"] == [self.profile["model"]] and meta["operator_confirmed"],
                        f"Unverified session at {slot}")
                require(raw is not None and meta["transfer_status"] == "complete", f"Incomplete reply at {slot}")
                source = safe_bytes(folder / "Generated.cs")
                require(digest(source) == meta["source_sha256"] and source == source_bytes(raw),
                        f"Archived source changed or extraction differs at {slot}")
        return rows

    def status(self, validated):
        rows = self.records()
        complete = [m for m in rows if m["state"] == "generated"]
        failed = [m["id"] for m in rows if m["state"] == "generation_failed"]
        active = [m for m in rows if m["state"] not in FINAL]
        remaining = len(self.order) - len(complete) - len(failed)
        current = active[0]["id"] if active else "none"
        upcoming = self.order[len(rows)] if len(rows) < len(self.order) else "none"
        evaluated = 0
        problems = []
        for meta in complete:
            result = self.runs / meta["id"] / "evaluation.json"
            if result.exists():
                status = read(result)["status"]
                if status == "evaluated":
                    evaluated += 1
                else:
                    problems.append(meta["id"] + " " + status)
        p = self.profile
        print(f'{p["agent"]} {p["cli"]} · {p["model"]} · effort {p["effort"]}')
        print(f"Completed {len(complete)}/20 | remaining {remaining} | failed {len(failed)} | incomplete {len(active)}")
        print(f"Current {current} ({active[0]['state']})" if active else f"Current none | next {upcoming}")
        print(f"Offline validation {'passed' if validated else 'required'} | evaluated {evaluated}/{len(complete)}")
        if failed or problems:
            print("Failed slots:", ", ".join(failed + problems))
        if active:
            print("Run directory:", self.runs / current)
        if rows and any(rows[0].get(k) != v for k, v in self.identity.items()):
            print("Study revision or settings differ. Return to the original checkout.")

    def prepare(self):
        rows = self.audit()
        if rows and rows[-1]["state"] not in FINAL:
            return self.runs / rows[-1]["id"], rows[-1]
        require(len(rows) < len(self.order), "All 20 scheduled slots have been used.")
        slot = self.order[len(rows)]
        folder = self.runs / slot
        self.runs.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.base) as temporary:
            stage = Path(temporary)
            write_files(stage / "inputs", material(slot[0]))
            prompt, hashes = bundle(stage / "inputs", slot[0])
            (stage / "prompt.txt").write_text(prompt)
            (stage / "inbox").mkdir()
            meta = dict(self.identity, id=slot, condition=slot[0], position=len(rows) + 1,
                        state="prepared", inputs=hashes, prompt_sha256=digest(prompt.encode()),
                        prepared_utc=now(), sessions=[], usage=None, actual_usd=None,
                        estimated_usd=None, seconds=None, observed_models=[])
            write_json(stage / "run.json", meta)
            stage.rename(folder)
        return folder, meta

    def active(self, *, damaged=False):
        rows = self.audit(allow_current_damage=damaged)
        require(rows and rows[-1]["state"] not in FINAL, "No open slot. Use manual next.")
        meta = rows[-1]
        return self.runs / meta["id"], meta

    def verify(self):
        rows = self.audit()
        with tempfile.TemporaryDirectory(dir=LAB) as tmp:
            for arm in ARMS:
                dest = Path(tmp) / arm
                write_files(dest, material(arm))
                _, hashes = bundle(dest, arm)
                if rows and rows[-1]["state"] not in FINAL and rows[-1]["condition"] == arm:
                    dest = self.runs / rows[-1]["id"] / "inputs"
                version = interactive.probe(self.agent, dest, hashes)
                print(f"{arm} · {len(hashes)} read-only files · {version}")
        print("Verified mounts, clean session, pinned client, restrictions and existing evidence.")

    def opened(self, folder, meta, version):
        require(meta["state"] == "prepared" and inbox(folder) is None, "Slot already used or inbox populated")
        input_check(folder, meta)
        meta["sessions"].append(dict(opened_utc=now(), version=version))
        meta.update(state="opened", started_utc=meta["sessions"][-1]["opened_utc"])
        save(folder / "run.json", meta)

    def exited(self, folder, meta, exit_code):
        ended = now()
        elapsed = datetime.fromisoformat(ended) - datetime.fromisoformat(meta["started_utc"])
        meta["sessions"][-1].update(exited_utc=ended, exit_code=exit_code)
        meta.update(state="exited", ended_utc=ended, session_seconds=round(elapsed.total_seconds(), 3))
        save(folder / "run.json", meta)

    def collect(self, *, confirmed=False, failure=None, unsubmitted=False):
        folder, meta = self.active(damaged=bool(failure))
        require(meta["state"] in ("opened", "exited"), "Open the prepared interactive session first.")
        raw = inbox(folder)
        session = meta["sessions"][-1]
        if unsubmitted:
            require("transfer_started_utc" not in session, "Transfer already started. Recover it or record failure.")
            require(raw is None and not (folder / "Generated.cs").exists(), "A response already exists.")
            session["operator_declared_unsubmitted_utc"] = now()
            meta.update(state="prepared", started_utc=None, ended_utc=None, session_seconds=None)
            save(folder / "run.json", meta)
            print("Recorded an unsubmitted session. The same slot remains prepared.")
            return
        if failure is not None:
            require(failure.strip(), "Provide a reason for the unsuccessful attempt.")
        else:
            require(confirmed, "Confirm one submission, the displayed model and effort, and no tool use.")
        # Persist the submission decision before reading even the first byte.
        session.setdefault("transfer_started_utc", now())
        save(folder / "run.json", meta)
        if raw is None and failure is None:
            raw = capture_reply(folder)
        transfer = confirm_transfer(raw, failure is not None)
        if transfer is None:
            print("Slot open. Resume in a terminal with manual collect. Never resubmit the prompt.")
            return
        require(inbox(folder) == raw, "Reply changed during confirmation. Inspect the transfer.")
        if transfer == "no-code":
            failure = "Operator confirmed a refusal or reply without code"
            transfer = "complete"
        if failure is not None:
            require(not (folder / "Generated.cs").exists(), "An import started. Finish archiving the original.")
            try:
                input_check(folder, meta)
            except (OSError, ValueError):
                meta["input_damage"] = True
            meta.update(state="generation_failed", failure=failure, operator_confirmed=confirmed, source_sha256=None)
            write_json(folder / "evaluation.json", dict(status="generation_failed", compiled=None, cases={}, metrics={}))
            write_json(folder / "review.json", [])
        else:
            input_check(folder, meta)
            require(not (folder / "evaluation.json").exists(), "A failure record already exists. Finish recording it.")
            extracted = source_bytes(raw)
            source = folder / "Generated.cs"
            if source.exists():
                require(safe_bytes(source) == extracted, "Conflicting archive. Inspect the interrupted import.")
            else:
                with tempfile.TemporaryDirectory(dir=folder) as temporary:
                    staged = Path(temporary) / "Generated.cs"
                    staged.write_bytes(extracted)
                    staged.rename(source)
            meta.update(state="generated", observed_models=[meta["model"]], operator_confirmed=True,
                        source_sha256=digest(extracted))
        meta.update(collected_utc=now(), transfer_status=transfer,
                    response_sha256=digest(raw) if raw is not None else None)
        save(folder / "run.json", meta)
        print(f'{folder.name} archived as {meta["state"]}.')

    def next(self, prepare_only):
        folder, meta = self.prepare()
        if meta["state"] != "prepared":
            print("Session already opened. Use manual collect to finish this slot. Never resubmit a prompt.")
            return
        version = interactive.probe(self.agent, folder / "inputs", meta["inputs"])
        prompt = input_check(folder, meta)
        print(f"Run {folder.name} · {version} · {meta['model']} · {meta['effort']} effort")
        print("Copy only the prompt between the markers. You can also use a second terminal:")
        print(f"cat '{folder / 'prompt.txt'}'")
        print("--- BEGIN PROMPT ---")
        print(prompt, end="")
        print("--- END PROMPT ---")
        print("Sign in via your subscription. Check model and effort. Paste once, copy the entire reply, then exit.")
        print("Decline any tools, edits, feedback or follow-up. A failed submission consumes the slot.")
        if prepare_only or not (sys.stdin.isatty() and sys.stdout.isatty()):
            print(f"Run ./lab manual next --agent {self.agent} in a terminal to open this prepared slot.")
            return
        if input("Type open to enter the empty interactive CLI, or Enter to pause > ") != "open":
            return
        self.opened(folder, meta, version)
        code = interactive.open_terminal(self.agent, folder / "inputs")
        self.exited(folder, meta, code)
        print(f"CLI exited ({code}). Confirm one submission, the specified model and effort, and zero tool calls.")
        if input("Type yes to import the reply now, or Enter to pause > ") == "yes":
            self.collect(confirmed=True)
        else:
            print(f"Resume with ./lab manual collect --agent {self.agent} (see --help for failure options).")


def main():
    parser = argparse.ArgumentParser(prog="./lab manual", description=__doc__)
    parser.add_argument("action", choices=["next", "status", "verify", "collect", "install", "evaluate", "report"])
    parser.add_argument("--agent", choices=interactive.PROFILES, default="claude")
    parser.add_argument("--prepare-only", action="store_true", help="Prepare without opening a terminal")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--failed", metavar="REASON", help="Archive an unsuccessful submission and consume its slot")
    group.add_argument("--unsubmitted", action="store_true", help="Attest no prompt was sent and reopen the same slot")
    group.add_argument("--confirm", action="store_true", help="Attest session only. Transfer confirmation requires a terminal")
    args = parser.parse_args()
    if args.action != "collect" and (args.confirm or args.unsubmitted or args.failed is not None):
        parser.error("Use collection flags only with collect")
    if args.action != "next" and args.prepare_only:
        parser.error("Use --prepare-only with next")
    if args.action == "install":
        interactive.install(args.agent)
        return
    signature = fingerprint()
    valid = STAMP.is_file() and read(STAMP)["fingerprint"] == signature
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    study = Study(args.agent, LAB / "manual", revision, signature)
    if args.action == "next":
        require(valid, "Run ./lab validate first.")
        study.next(args.prepare_only)
    elif args.action == "verify":
        study.verify()
        require(valid, "Offline validation is missing or stale. Run ./lab validate.")
    elif args.action == "collect":
        if args.failed is not None or args.unsubmitted:
            study.collect(failure=args.failed, unsubmitted=args.unsubmitted)
        else:
            if not args.confirm:
                require(sys.stdin.isatty(), "Use --confirm with an original response on stdin.")
                require(input("One submission, specified model and effort, no tools? Type yes > ") == "yes",
                        "Slot remains open.")
            study.collect(confirmed=True)
    elif args.action in ("evaluate", "report"):
        rows = study.audit()
        require(rows and rows[-1]["state"] in FINAL, "Collect the current response before analysis.")
        if args.action == "evaluate":
            evaluate_folders([study.runs / m["id"] for m in rows])
        else:
            require(all((study.runs / m["id"] / "evaluation.json").exists() for m in rows),
                    "Run manual evaluate for this agent first.")
            analyze(study.runs, study.base / "report")
    study.status(valid)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"Manual workflow stopped. {exc}")
    except (KeyboardInterrupt, EOFError):
        sys.exit("Paused. Use ./lab manual status with the same --agent before continuing.")
