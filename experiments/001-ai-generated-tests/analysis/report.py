"""Descriptive analysis of reviewed generation-level evidence."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import statistics as stats

IDS = [f"D{i:02}" for i in range(1, 13)]
ARMS = "ABCD"
MEASURES = ["detection_rate", "detected", "reinforced", "reinforcing_cases", "has_reinforcement",
            "test_count", "invalid_rate", "line", "branch", "mutation", "generation_seconds",
            "evaluation_seconds", "session_seconds", "input_tokens", "output_tokens", "cache_read_tokens",
            "cache_write_tokens", "tokens", "estimated_usd", "actual_usd"]


def read(path):
    return json.loads(path.read_text())


def ratio(num, den):
    return num / den if den else None


def summarize(values):
    valid = [x for x in values if x is not None]
    if not valid:
        return {"n": 0}
    return dict(n=len(valid), mean=stats.mean(valid), median=stats.median(valid),
                min=min(valid), max=max(valid), sd=stats.stdev(valid) if len(valid) > 1 else None)


def check_study(folders, control):
    identity = None
    prompts = {}
    for folder in folders:
        meta = read(folder / "run.json")
        if meta["kind"] not in (("control",) if control else ("claude", "manual")):
            raise ValueError("Mixed provenance")
        if control:
            continue
        if (not re.fullmatch(r"[A-D][1-5]", folder.name) or folder.name != meta["id"]
                or meta["condition"] != folder.name[0] or meta["state"] not in ("generated", "generation_failed")):
            raise ValueError(f"Invalid primary attempt {folder.name}")
        if meta.get("observed_models") and meta["observed_models"] != [meta["model"]]:
            raise ValueError(f"Model mismatch in {folder.name}")
        fields = ("kind", "model", "cli", "settings", "agent", "billing", "fingerprint", "commit", "sdk", "analysis_image")
        if meta["kind"] == "manual":
            fields += ("effort", "binary_sha256")
            if (meta["billing"] != "subscription" or meta["effort"] != meta["settings"]["effort"]
                    or meta["agent"] not in ("Claude Code", "OpenAI Codex")
                    or meta["actual_usd"] is not None or meta["estimated_usd"] is not None
                    or (meta["state"] == "generated" and
                        (not meta["operator_confirmed"] or meta["observed_models"] != [meta["model"]]))):
                raise ValueError("Inconsistent manual session evidence")
        current = [meta[k] for k in fields]
        if identity is not None and identity != current:
            raise ValueError("Incompatible study revisions or configurations")
        identity = current
        prompt = (meta["prompt_sha256"], meta["inputs"])
        if prompts.setdefault(meta["condition"], prompt) != prompt:
            raise ValueError("Inputs changed within a condition")


def suite_passed(cases, version):
    values = [(c["outcomes"][version], c["repeat"][version]) for c in cases.values()]
    if not values or any(a != b or a not in ("Passed", "Failed") for a, b in values):
        return None
    return all(a == "Passed" for a, _ in values)


def score(folder):
    meta = read(folder / "run.json")
    ev = read(folder / "evaluation.json")
    review = read(folder / "review.json")
    if meta["id"] != folder.name or meta["condition"] not in list(ARMS):
        raise ValueError(f"Invalid run ID or condition in {folder}")
    cases = ev["cases"]
    good = ev["status"] == "evaluated"
    if ev["status"] not in ("evaluated", "evaluation_failed", "generation_failed", "compile_failed"):
        raise ValueError("Unknown evaluation status")
    if meta["kind"] != "control" and (meta["state"] == "generation_failed") != (ev["status"] == "generation_failed"):
        raise ValueError("Inconsistent generation status")
    if good != bool(cases) or (good and ev["compiled"] is not True):
        raise ValueError("Inconsistent case count")
    reference = suite_passed(cases, "reference")
    combined = suite_passed(cases, "combined")
    green_before_fix = combined and not reference if None not in (reference, combined) else None
    if (good and ev["eligible"] != (reference is True)) or (ev["metrics"] and not ev.get("eligible")):
        raise ValueError("Inconsistent reference eligibility")
    for case in cases.values():
        outcomes = case["outcomes"]
        versions = {"reference", "combined", *IDS}
        if set(outcomes) != versions or set(case["repeat"]) != versions:
            raise ValueError("Incomplete variant matrix")
        stable = outcomes == case["repeat"] and set(outcomes.values()) <= {"Passed", "Failed"}
        direction = "detect" if outcomes["reference"] == "Passed" else "reinforce"
        expected_pairs = {f: direction for f in IDS if stable and outcomes[f] != outcomes["reference"]}
        if case["stable"] != stable or case["candidates"] != expected_pairs:
            raise ValueError("Inconsistent case attribution")
    expected = {(name, fault, direction) for name, case in cases.items()
                for fault, direction in case["candidates"].items()}
    accepted = set()
    for entry in review:
        key = (entry["case"], entry["fault"], entry["direction"])
        if key not in expected or entry["decision"] not in ("accept", "reject") or not entry["reason"].strip():
            raise ValueError(f"Incomplete or invalid review in {folder.name}: {key}")
        expected.remove(key)
        if entry["decision"] == "accept":
            accepted.add(key)
    if expected:
        raise ValueError(f"Missing decisions in {folder.name}")
    detected = sorted({f for n, f, d in accepted if d == "detect"})
    reinforced = sorted({f for n, f, d in accepted if d == "reinforce"})
    invalid = sum(not any(n == name for n, _, _ in accepted)
                  and not (c["stable"] and set(c["outcomes"].values()) == {"Passed"})
                  for name, c in cases.items())
    usage = meta.get("usage") or {}
    tokens = [usage.get(k) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                     "cache_creation_input_tokens")]
    actual = meta.get("actual_usd")
    if actual is not None and (meta["billing"] != "api" or not math.isfinite(actual) or actual < 0):
        raise ValueError("Invalid verified API cost")
    return dict(id=meta["id"], condition=meta["condition"], status=ev["status"], compiled=ev["compiled"],
                agent=meta.get("agent"), model=meta.get("model"), effort=meta.get("effort"), cli=meta.get("cli"),
                position=meta.get("position"), session_seconds=meta.get("session_seconds"),
                observed_model=next(iter(meta.get("observed_models") or []), None),
                reference_passed=reference, combined_passed=combined, green_before_fix=green_before_fix,
                error=ev.get("error"), eligible=ev.get("eligible"), detected_ids=detected,
                reinforced_ids=reinforced, detection_rate=len(detected) / 12, detected=len(detected),
                reinforced=len(reinforced), has_reinforcement=int(bool(reinforced)),
                reinforcing_cases=len({n for n, _, d in accepted if d == "reinforce"}),
                test_count=len(cases) if good else None, invalid=invalid if good else None,
                invalid_rate=ratio(invalid, len(cases)), generation_seconds=meta.get("seconds"),
                evaluation_seconds=ev.get("evaluation_seconds"), estimated_usd=meta.get("estimated_usd"),
                actual_usd=actual, input_tokens=tokens[0], output_tokens=tokens[1],
                cache_read_tokens=tokens[2], cache_write_tokens=tokens[3],
                tokens=sum(tokens) if None not in tokens else None,
                **{k: ev["metrics"].get(k) for k in ("line", "branch", "mutation")})


def group(rows):
    n = len(rows)
    cost = None
    if n and all(r["actual_usd"] is not None for r in rows):
        cost = ratio(sum(r["actual_usd"] for r in rows), sum(r["detected"] for r in rows))
    return dict(n=n, compiled=sum(r["compiled"] is True for r in rows),
                green_before_fix=sum(r["green_before_fix"] is True for r in rows),
                comparable_baselines=sum(r["green_before_fix"] is not None for r in rows),
                unreported_model=sum(r["observed_model"] is None for r in rows),
                compile_rate=ratio(sum(r["compiled"] is True for r in rows), n),
                eligible=sum(r["eligible"] is True for r in rows),
                pooled_invalid_rate=ratio(sum(r["invalid"] or 0 for r in rows),
                                          sum(r["test_count"] or 0 for r in rows)),
                cost_per_detection_usd=cost,
                measures={key: summarize([r[key] for r in rows]) for key in MEASURES},
                **{key: {f: sum(f in row[key] for row in rows) for f in IDS}
                   for key in ("detected_ids", "reinforced_ids")})


def show(x):
    return "—" if x is None else f"{x:.3f}"


def report(data, out, control):
    folders = sorted(p for p in data.iterdir() if p.is_dir())
    if not folders:
        raise ValueError("No attempts available")
    check_study(folders, control)
    rows = [score(p) for p in folders]
    first = rows[0]
    label = f'{first["agent"]} · {first["model"]}'
    if first["effort"]:
        label += f' · {first["effort"]}'
        rows.sort(key=lambda row: row["position"])
    title = "Synthetic controls · no AI observations" if control else f"{label} · {len(rows)}/20 attempts"
    summary = {}
    lines = ["# " + title, "", "Rates are fractions. Missing values are unavailable. SD is the sample standard deviation.", "",
             "| Arm | Population | n | Built | Eligible | Mean detection | Suites reinforcing | Invalid cases / cases |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for arm in ARMS:
        subset = [r for r in rows if r["condition"] == arm]
        summary[arm] = {}
        for kind, selected in [("attempted", subset), ("evaluable", [r for r in subset if r["status"] == "evaluated"])]:
            g = group(selected)
            summary[arm][kind] = g
            rates = g["measures"]
            lines.append(f'| {arm} | {kind} | {g["n"]} | {g["compiled"]} | {g["eligible"]} | '
                         f'{show(rates["detection_rate"].get("mean"))} | '
                         f'{show(rates["has_reinforcement"].get("mean"))} | {show(g["pooled_invalid_rate"])} |')
    lines += ["", "## Individual attempts", "", "| ID | Status | Detected | Reinforced | Reinforcing cases | Line | Branch | Mutation |",
              "|---|---|---|---|---:|---:|---:|---:|"]
    for r in rows:
        lines.append(f'| {r["id"]} | {r["status"]} | {", ".join(r["detected_ids"]) or "—"} | '
                     f'{", ".join(r["reinforced_ids"]) or "—"} | {r["reinforcing_cases"]} | '
                     f'{show(r["line"])} | {show(r["branch"])} | {show(r["mutation"])} |')
    flipped = [r["id"] for r in rows if r["green_before_fix"]]
    comparable = sum(r["green_before_fix"] is not None for r in rows)
    lines += ["", "## Combined implementation and correction", "",
              f'{len(flipped)} of {comparable} comparable suites passed on the combined implementation '
              f'and failed on the reference. Affected IDs include {", ".join(flipped) or "none"}.',
              "", "See runs.csv for timing and usage and summary.json for distributions and per-fault counts.",
              "Divide each fault count by n for the corresponding population. Empty groups have undefined rates."]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    with (out / "runs.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    from plots import charts
    charts(rows, summary, title, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--controls", action="store_true")
    args = parser.parse_args()
    report(Path("/data"), Path("/out"), args.controls)
