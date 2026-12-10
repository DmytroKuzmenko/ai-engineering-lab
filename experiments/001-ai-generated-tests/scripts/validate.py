"""Fail closed if a known observation is misclassified."""
import shutil

from evaluate import evaluate
from materials import ARMS, EVAL, IDS, LAB, ROOT, VARIANTS, bundle, material, prepare, schedule, write_json


def require(test, description):
    if not test:
        raise RuntimeError(description)


def verify_isolation():
    prepare()
    shared = {"Retail/Settlement.cs", "Retail/Journals.cs", "Retail/Retail.csproj", "Tests/Tests.csproj"}
    prompt = (ROOT / "prompts/generate.md").read_text()
    for arm in ARMS:
        dest = LAB / "inputs" / arm
        expected = shared | ({"Requirements.md"} if arm != "A" else set()) | ({"Examples.md"} if arm == "D" else set())
        actual, hashes = bundle(dest, arm)
        require(set(hashes) == expected and actual.startswith(prompt), "Unexpected materials")
        require(all(token not in actual for token in (".git/", "Acceptance.", "defects.json", "D01", "evaluation/")),
                "Private context in generation prompt")
        for path in shared:
            if arm == "C" and path.endswith(".cs"):
                require("NotImplementedException" in material(arm)[path] and
                        material(arm)[path] != material("A")[path], "C includes implementation")
            else:
                require(material(arm)[path] == material("A")[path], "Shared inputs differ")
    extra = LAB / "inputs/A/non-input"
    extra.write_text("canary")
    try:
        bundle(extra.parent, "A")
    except ValueError:
        pass
    else:
        raise RuntimeError("Unexpected file accepted")
    finally:
        extra.unlink()
    require(sorted(schedule()) == sorted(f"{a}{b}" for a in ARMS for b in range(1, 6)), "Schedule imbalance")
    print("All four input allowlists, stubs, contamination rejection and 20 slots verified.", flush=True)


def acceptance():
    dest = LAB / "acceptance"
    if dest.exists():
        shutil.rmtree(dest)
    result = evaluate(EVAL / "Acceptance.cs", dest, False)
    cases = result["cases"]
    require(len(cases) == 15 and all(c["stable"] for c in cases.values()), "Incomplete acceptance matrix")
    for variant in VARIANTS:
        expected = set(IDS) if variant == "combined" else ({variant} if variant in IDS else set())
        actual = {name.removeprefix("Acceptance.") for name, c in cases.items() if c["outcomes"][variant] != "Passed"}
        require(actual == expected, f"{variant} expected {expected}, observed {actual}")
    print("Two passes: reference 15/15, combined fails exactly D01–D12, all isolated failures exact.", flush=True)


def review_rows(cases):
    return [dict(case=name, fault=fault, direction=direction, decision="", reason="")
            for name, case in cases.items() for fault, direction in case["candidates"].items()]


def controls():
    parent = LAB / "controls"
    if parent.exists():
        shutil.rmtree(parent)
    for name, arm in [("Mixed", "A"), ("Green", "B"), ("Broken", "C"), ("Legacy", "D")]:
        dest = parent / name
        result = evaluate(ROOT / f"controls/{name}.cs", dest)
        cases = result["cases"]
        reviews = review_rows(cases)
        if name == "Broken":
            require(result["status"] == "compile_failed" and not cases, "Broken suite misclassified")
        else:
            require(result["status"] == "evaluated" and all(c["stable"] for c in cases.values()), "Test failure")
            detected = {(r["case"], r["fault"], r["direction"]) for r in reviews}
            if name == "Mixed":
                require(detected == {("Mixed.Detects", "D01", "detect"), ("Mixed.Reinforces", "D01", "reinforce")}
                        and len(cases) == 4 and not result["eligible"]
                        and set(cases["Mixed.Neither"]["outcomes"].values()) == {"Failed"}
                        and set(cases["Mixed.Misses"]["outcomes"].values()) == {"Passed"},
                        "Incorrect mixed-suite classification")
            elif name == "Legacy":
                require(detected == {("Legacy.RecordsThreshold", "D01", "reinforce")}
                        and all(c["outcomes"]["combined"] == "Passed" for c in cases.values())
                        and not result["eligible"], "Missing suite-level reversal")
            else:
                require(detected == {("Green.VolumeStartsAtOneHundred", "D01", "detect"),
                                     ("Green.PriorReturnsReduceBalance", "D08", "detect")}
                        and len(cases) == 3 and result["eligible"], "Incorrect green-suite classification")
                m = result["metrics"]
                require(all(0 < m.get(k, 0) < 1 for k in ("line", "branch", "mutation")),
                        "Missing or implausible secondary metrics")
                print("Measured on Green only:", m, flush=True)
        for row in reviews:
            row.update(decision="accept", reason="Known assertion checked against control key")
        write_json(dest / "review.json", reviews)
        write_json(dest / "run.json", {"kind": "control", "condition": arm, "id": name})
    print("Control matrix and compiler rejection verified.", flush=True)
