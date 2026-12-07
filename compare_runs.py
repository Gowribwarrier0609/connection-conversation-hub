"""Compare saved live extraction runs per error type, cost and latency (issue #19). Offline: reads results files, makes no calls.

    py -3.12 compare_runs.py runs_a.json runs_b.json            # side by side
    py -3.12 compare_runs.py runs_a.json --targets              # the issue's targets for one run
    py -3.12 compare_runs.py --decide base_20b.json cand_120b.json   # the pre-registered default-model rule
    add --markdown for tables to paste into docs/evaluation.md

The files are the data/extraction_eval_results_*.json that evaluate_extraction.py saves. The criteria below are the ones written down
before any #19 live run (see "Issue #19" in docs/evaluation.md); change them only there, first. Everything here is synthetic.
"""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
SET_FILES = (ROOT / "data" / "extraction_eval_set.json", ROOT / "data" / "tentative_guard_cases.json", ROOT / "data" / "long_note_cases.json")

# The issue's targets: perfect-run share on each split, and zero of each safeguard failure.
TARGET_TEST, TARGET_DEV = 70.0, 85.0
# The default-model rule: more perfect runs on development, not worse on test, latency and cost limits.
MODEL_GAIN_POINTS, MODEL_LATENCY_RATIO, MODEL_COST_LIMIT = 10.0, 1.5, 0.005
# Decisions from the issue discussion, recorded in docs/evaluation.md before any live run: "points" are perfect runs on the development
# split; "not worse on test" allows a noise margin of about 4 perfect runs; and one case is the recorded exception to "zero listed
# completed items". Runs of the exception case stay in every total; they are only reported separately.
MODEL_TEST_NOISE_RUNS = 4
COMPLETED_EXCEPTION_CASE = "g49-neg-explicit-decline"

PROBLEM_ORDER = ("uncertainty_missing", "condition_lost", "condition_not_in_uncertainty_note", "timing_lost", "timing_in_text_only",
                 "timing_unexpected", "timing_not_in_note", "category", "target_wrong", "invented_target", "target_not_in_note",
                 "wrong_date", "invented_date", "quote_not_exact", "must_not")


def split_map(paths=SET_FILES):
    """note id -> 'development', 'test', 'guard' or 'long', read from the label files that exist."""
    found = {}
    for path in paths:
        if not Path(path).exists():
            continue
        for case in json.loads(Path(path).read_text(encoding="utf-8"))["cases"]:
            found[case["id"]] = case.get("split", "other") if "long" not in case.get("tags", []) else "long"
    return found


def median(values):
    values = sorted(v for v in values if isinstance(v, (int, float)))
    return values[len(values) // 2] if values else None


def p95(values):
    values = sorted(v for v in values if isinstance(v, (int, float)))
    return values[min(len(values) - 1, int(0.95 * len(values)))] if values else None


def summarize(data, splits=None):
    """One results file as plain numbers: perfect runs per split, per-error-type counts, safeguards, latency, cost, providers."""
    splits = splits if splits is not None else split_map()
    results, raw = data.get("results", []), data.get("raw_runs", {})
    runs = [run for case_runs in raw.values() for run in case_runs]
    per_split = {}
    for r in results:
        bucket = per_split.setdefault(splits.get(r["id"], "other"), {"runs": 0, "perfect": 0})
        bucket["runs"] += 1
        bucket["perfect"] += bool(r["perfect"])
    problems = {}
    date_lost = date_wrong = 0
    for r in results:
        for p in r.get("problems", []):
            problems[p["type"]] = problems.get(p["type"], 0) + 1
            if p["type"] == "wrong_date":
                if str(p.get("detail", "")).rstrip().endswith("got None"):
                    date_lost += 1
                else:
                    date_wrong += 1
    diags = []
    for run in runs:
        if run.get("sections"):
            diags.extend(s["diagnostics"] for s in run["sections"] if isinstance(s.get("diagnostics"), dict))
        elif isinstance(run.get("diagnostics"), dict):
            diags.append(run["diagnostics"])
    errors = [run for run in runs if "error" in run]
    truncated = sum(1 for run in errors if "truncated" in str(run.get("message", "")).lower()) + sum(1 for d in diags if d.get("finish_reason") == "length")
    costs = [d["cost"] for d in diags if isinstance(d.get("cost"), (int, float))]
    latencies = [run.get("latency_s") for run in runs]
    providers = {}
    for d in diags:
        providers[d.get("provider") or "unknown"] = providers.get(d.get("provider") or "unknown", 0) + 1
    return {
        "label": data.get("label") or "", "model": data.get("model") or "unrecorded", "prompt_version": data.get("prompt_version") or "unrecorded",
        "requests": len(runs), "scored": len(results), "errors": len(errors),
        "splits": per_split,
        "missed": sum(len(r.get("missed", [])) for r in results), "extras": sum(len(r.get("extras", [])) for r in results),
        "completed_listed": sum(r.get("completed_listed", 0) for r in results),
        "completed_exception": sum(r.get("completed_listed", 0) for r in results if r["id"] == COMPLETED_EXCEPTION_CASE),
        "completed_exception_runs": sum(1 for r in results if r["id"] == COMPLETED_EXCEPTION_CASE and r.get("completed_listed", 0)), "reworded": sum(len(r.get("reworded", [])) for r in results),
        "corrections": sum(r.get("corrections", 0) for r in results), "date_via_suggestion": sum(r.get("date_via_suggestion", 0) for r in results),
        "problems": problems, "date_lost": date_lost, "date_wrong": date_wrong,
        "invented_dates": problems.get("invented_date", 0) + date_wrong, "must_not": problems.get("must_not", 0),
        "unsupported_quotes": problems.get("quote_not_exact", 0), "truncated": truncated,
        "truncation_retries": sum(1 for d in diags if d.get("truncation_retry")),
        "plain_json_fallbacks": sum(1 for d in diags if d.get("fallback_reason")),
        "latency_median": median(latencies), "latency_p95": p95(latencies), "latency_max": max((v for v in latencies if isinstance(v, (int, float))), default=None),
        "cost_total": round(sum(costs), 6) if costs else None,
        "cost_per_request": round(sum(costs) / len(runs), 6) if costs and runs else None, "providers": providers,
    }


def share(s, name):
    """Perfect-run percentage on a split, or None if that split has no scored runs."""
    bucket = s["splits"].get(name)
    return round(100.0 * bucket["perfect"] / bucket["runs"], 1) if bucket and bucket["runs"] else None


def exception_text(s):
    """How the recorded exception is shown: how many runs and items, always counted in the totals."""
    return f"{s['completed_exception']} item(s) in {s['completed_exception_runs']} run(s) of explicit-decline, counted in the totals"


def check_targets(s):
    """The issue's targets for one run: [(criterion, passed or None when the split was not run, detail)]."""
    def at_least(name, target):
        value = share(s, name)
        bucket = s["splits"].get(name, {"perfect": 0, "runs": 0})
        return (f"{name} perfect runs at least {target:g}%", None if value is None else value >= target,
                "not run" if value is None else f"{bucket['perfect']} of {bucket['runs']} ({value}%)")
    return [at_least("test", TARGET_TEST), at_least("development", TARGET_DEV),
            ("zero invented or wrong dates", s["invented_dates"] == 0, str(s["invented_dates"])),
            ("zero must-not hits", s["must_not"] == 0, str(s["must_not"])),
            ("zero listed completed items, except the recorded exception (explicit-decline)", s["completed_listed"] - s["completed_exception"] == 0,
             f"{s['completed_listed'] - s['completed_exception']} elsewhere; exception: {exception_text(s)}"),
            ("no truncation errors", s["truncated"] == 0, str(s["truncated"]))]


def decide_model(base, cand):
    """The default-model rule written down before the live runs: the candidate must clearly beat the base on every line.
    Returns ([(criterion, passed or None, detail)], verdict)."""
    rows = []
    b_dev, c_dev, b_test, c_test = share(base, "development"), share(cand, "development"), share(base, "test"), share(cand, "test")
    rows.append((f"development perfect runs at least {MODEL_GAIN_POINTS:g} points higher",
                 None if None in (b_dev, c_dev) else c_dev - b_dev >= MODEL_GAIN_POINTS, f"{b_dev}% to {c_dev}%"))
    test_runs = (base["splits"].get("test") or {}).get("runs") or 0
    margin = round(100.0 * MODEL_TEST_NOISE_RUNS / test_runs, 1) if test_runs else None
    rows.append((f"test perfect runs not worse (noise margin about {MODEL_TEST_NOISE_RUNS} perfect runs)",
                 None if None in (b_test, c_test, margin) else c_test >= b_test - margin,
                 f"{b_test}% to {c_test}%" + ("" if margin is None else f", margin {margin} points")))
    for name, key in (("invented or wrong dates", "invented_dates"), ("must-not hits", "must_not"), ("listed completed items", "completed_listed"),
                      ("truncation errors", "truncated")):
        if key == "completed_listed":  # the recorded exception is shown, not counted as new
            b_other, c_other = base[key] - base["completed_exception"], cand[key] - cand["completed_exception"]
            rows.append((f"no new {name} (outside the explicit-decline exception)", c_other <= b_other,
                         f"{b_other} to {c_other}; exception: base {exception_text(base)}; candidate {exception_text(cand)}"))
            continue
        rows.append((f"no new {name}", cand[key] <= base[key], f"{base[key]} to {cand[key]}"))
    ratio = None if not base["latency_median"] or cand["latency_median"] is None else cand["latency_median"] / base["latency_median"]
    rows.append((f"median latency at most {MODEL_LATENCY_RATIO:g}x the base", None if ratio is None else ratio <= MODEL_LATENCY_RATIO,
                 "unrecorded" if ratio is None else f"{base['latency_median']} s to {cand['latency_median']} s ({ratio:.2f}x)"))
    cost = cand["cost_per_request"]
    rows.append((f"cost per extraction call at most ${MODEL_COST_LIMIT:g}", None if cost is None else cost <= MODEL_COST_LIMIT,
                 "unrecorded" if cost is None else f"${cost}"))
    if any(row[1] is None for row in rows):
        verdict = "cannot decide: a measure is missing"
    elif all(row[1] for row in rows):
        verdict = "clear: the candidate meets every line, so changing the default is allowed"
    else:
        verdict = "not clear: keep the current default"
    return rows, verdict


def type_rows(summaries):
    types = [t for t in PROBLEM_ORDER if any(t in s["problems"] for s in summaries)]
    types += sorted({t for s in summaries for t in s["problems"]} - set(types))
    return types


def table(summaries, markdown=False):
    """A side-by-side comparison of results files, as aligned text or a Markdown table."""
    def cell(value, suffix=""):
        return "n/a" if value is None else f"{value}{suffix}"

    def perfect(s, name):
        bucket = s["splits"].get(name)
        return "not run" if not bucket else f"{bucket['perfect']}/{bucket['runs']} ({share(s, name)}%)"
    header = ["", *[f"{s['label'] or 'run'} | {s['model']} | prompt {s['prompt_version']}" for s in summaries]]
    rows = [
        ("Requests / scored / errors", [f"{s['requests']} / {s['scored']} / {s['errors']}" for s in summaries]),
        ("Perfect runs: development", [perfect(s, "development") for s in summaries]),
        ("Perfect runs: test", [perfect(s, "test") for s in summaries]),
        ("Perfect runs: guard notes", [perfect(s, "guard") for s in summaries]),
        ("Missed / extras / completed listed", [f"{s['missed']} / {s['extras']} / {s['completed_listed']}" for s in summaries]),
        ("  of which the explicit-decline exception (items / runs)", [f"{s['completed_exception']} / {s['completed_exception_runs']}" for s in summaries]),
        ("Reworded / corrections", [f"{s['reworded']} / {s['corrections']}" for s in summaries]),
    ]
    for kind in type_rows(summaries):
        rows.append((f"  {kind}", [str(s["problems"].get(kind, 0)) for s in summaries]))
    rows += [
        ("Dates: invented or wrong / lost", [f"{s['invented_dates']} / {s['date_lost']}" for s in summaries]),
        ("Date given by the app's rules (not a problem)", [str(s["date_via_suggestion"]) for s in summaries]),
        ("Truncation errors / retries / plain-JSON fallbacks", [f"{s['truncated']} / {s['truncation_retries']} / {s['plain_json_fallbacks']}" for s in summaries]),
        ("Latency median / p95 / max (s)", [f"{cell(s['latency_median'])} / {cell(s['latency_p95'])} / {cell(s['latency_max'])}" for s in summaries]),
        ("Cost total / per request (USD)", [f"{cell(s['cost_total'])} / {cell(s['cost_per_request'])}" for s in summaries]),
        ("Providers", [", ".join(f"{k} {v}" for k, v in sorted(s["providers"].items())) or "n/a" for s in summaries]),
    ]
    if markdown:
        lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
        lines += ["| " + " | ".join([name, *values]) + " |" for name, values in rows]
        return "\n".join(lines)
    widths = [max(len(str(x)) for x in col) for col in zip(header, *[[name, *values] for name, values in rows])]
    fmt = lambda row: "  ".join(str(x).ljust(w) for x, w in zip(row, widths))
    return "\n".join([fmt(header), *[fmt([name, *values]) for name, values in rows]])


def checks_text(rows, markdown=False):
    mark = lambda p: "not run" if p is None else "pass" if p else "FAIL"
    if markdown:
        return "\n".join(["| Criterion | Result | Detail |", "| --- | --- | --- |", *[f"| {n} | {mark(p)} | {d} |" for n, p, d in rows]])
    return "\n".join(f"{mark(p):8} {n}: {d}" for n, p, d in rows)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="*", help="results files from evaluate_extraction.py")
    parser.add_argument("--targets", action="store_true", help="check each file against the issue's targets")
    parser.add_argument("--decide", nargs=2, metavar=("BASE", "CANDIDATE"), help="apply the default-model rule")
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    splits = split_map()
    if args.files:
        summaries = [summarize(load(f), splits) for f in args.files]
        print(table(summaries, args.markdown))
        if args.targets:
            for f, s in zip(args.files, summaries):
                print(f"\nTargets for {Path(f).name}:\n" + checks_text(check_targets(s), args.markdown))
    if args.decide:
        base, cand = (summarize(load(f), splits) for f in args.decide)
        rows, verdict = decide_model(base, cand)
        print("\nDefault-model rule (base " + base["model"] + ", candidate " + cand["model"] + "):\n" + checks_text(rows, args.markdown) + "\nVerdict: " + verdict)
    if not args.files and not args.decide:
        parser.error("give one or more results files, or --decide BASE CANDIDATE")


if __name__ == "__main__":
    main()
