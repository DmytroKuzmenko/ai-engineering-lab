"""Trusted inputs. Generation never receives the experiment tree."""
import hashlib
import json
import random
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / ".lab"
SRC = ROOT / "src/Retail"
EVAL = ROOT / "evaluation"
DEFECTS = json.loads((EVAL / "defects.json").read_text())
IDS = [f"D{i:02}" for i in range(1, 13)]
VARIANTS = ["reference", "combined", *IDS]
ARMS = "ABCD"


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def schedule():
    rng = random.Random(1001)
    return [f"{arm}{block}" for block in range(1, 6) for arm in rng.sample(ARMS, 4)]


def sources(variant):
    files = {p.name: p.read_text() for p in SRC.glob("*.cs")}
    if [d[0] for d in DEFECTS] != IDS or variant not in VARIANTS:
        raise ValueError("Unexpected source variant or defect register")
    for fault, before, after in DEFECTS:
        if variant in ("combined", fault):
            if sum(s.count(before) for s in files.values()) != 1 or before == after:
                raise ValueError(f"{fault} is no longer a unique edit")
            files = {k: s.replace(before, after) for k, s in files.items()}
    return files


def project(variant):
    return {"Retail/Retail.csproj": (SRC / "Retail.csproj").read_text(),
            "Tests/Tests.csproj": (EVAL / "Tests.csproj").read_text(),
            **{"Retail/" + k: v for k, v in sources(variant).items()}}


def material(arm):
    if arm not in ARMS or len(arm) != 1:
        raise ValueError("Unknown condition")
    files = project("combined")
    if arm == "C":
        for name in ("Journals.cs", "Settlement.cs"):
            files["Retail/" + name] = (ROOT / "specifications/api" / name).read_text()
    if arm != "A":
        files["Requirements.md"] = (ROOT / "specifications/contract.md").read_text()
    if arm == "D":
        files["Examples.md"] = (ROOT / "specifications/examples.md").read_text()
    return files


def write_files(dest, files):
    for name, value in files.items():
        path = dest / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)


def verify_workspace(dest, arm):
    expected = material(arm)
    paths = list(dest.rglob("*"))
    if any(p.is_symlink() for p in paths):
        raise ValueError("Workspace contains a symlink")
    actual = {p.relative_to(dest).as_posix(): p.read_bytes() for p in paths if p.is_file()}
    if actual != {k: v.encode() for k, v in expected.items()}:
        raise ValueError("Workspace is contaminated")
    return {k: digest(v) for k, v in actual.items()}


def bundle(dest, arm):
    hashes = verify_workspace(dest, arm)
    prompt = (ROOT / "prompts/generate.md").read_text()
    for name in sorted(hashes):
        prompt += f"\n--- {name} ---\n{(dest / name).read_text()}"
    return prompt, hashes


def prepare():
    target = LAB / "inputs"
    if target.exists():
        shutil.rmtree(target)
    for arm in ARMS:
        dest = target / arm
        write_files(dest, material(arm))
        prompt, hashes = bundle(dest, arm)
        print(f"{arm}: {len(hashes)} files, {len(prompt.encode())} prompt bytes")
    write_json(LAB / "schedule.json", schedule())


def build_tree():
    dest = LAB / "build"
    if dest.exists():
        shutil.rmtree(dest)
    for variant in VARIANTS:
        write_files(dest / variant, project(variant))
    write_files(dest / "surface", material("C"))
    shutil.copytree(EVAL / "Surface", dest / "Surface")
