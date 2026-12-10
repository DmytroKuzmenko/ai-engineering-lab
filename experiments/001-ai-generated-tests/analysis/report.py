"""Descriptive analysis of reviewed generation-level evidence."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics as stats

IDS = [f"D{i:02}" for i in range(1, 13)]
ARMS = "ABCD"
MEASURES = ["detection_rate", "detected", "reinforced", "reinforcing_cases", "has_reinforcement",
            "test_count", "invalid_rate", "line", "branch", "mutation", "generation_seconds",
            "evaluation_seconds", "input_tokens", "output_tokens", "cache_read_tokens",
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


def score(folder):
    meta = read(folder / "run.json")
    ev = read(folder / "evaluation.json")
    review = read(folder / "review.json")
    if meta["id"] != folder.name or meta["condition"] not in list(ARMS):
        raise ValueError(f"Invalid run ID or condition in {folder}")
    cases = ev["cases"]
    good = ev["status"] == "evaluated"
    if good != bool(cases):
        raise ValueError("Inconsistent case count")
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
    for p in folders:
        meta = read(p / "run.json")
        if meta["kind"] != ("control" if control else "claude"):
            raise ValueError("Mixed provenance")
    rows = [score(p) for p in folders]
    title = "Synthetic controls · no AI observations" if control else f"Claude Code · {len(rows)}/20 attempts"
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
    lines += ["", "See runs.csv for timing and usage and summary.json for distributions and per-fault counts.",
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
