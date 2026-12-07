"""Score extraction against the labeled evaluation set (issue #17).

Offline self-check of the labels (no server, no key, no quota):
    python3.12 evaluate_extraction.py --self-check
Score recorded responses ({case_id: [{"items": [...]}, ...]}):
    python3.12 evaluate_extraction.py --responses runs.json --split test
Live run against a server you started with your own key (consumes quota; drafts are discarded, nothing is approved):
    python3.12 evaluate_extraction.py --port 8766 --split test --runs 3

Two servers compared in one process, one request at a time, alternating between them (issue #19; for example the 20b and the 120b,
each server started by you with its own OPENROUTER_MODEL and your key), one results file per server:
    python3.12 evaluate_extraction.py --ports 8781,8782 --labels 20b,120b --split development --runs 3 --pause 3
Both servers get the same note one request after the other, and which one goes first swaps every time, so neither always runs first
(time of day, rate limits and provider routing affect both alike). Each server gets its own file, which compare_runs.py reads.

Labels live in data/extraction_eval_set.json. Matching proposals to expected items uses the 'keywords' helper in each
label; unmatched items are reported for human review, so read the per-case details, not only the totals.
Results are written under data/ (ignored by git). Everything here is synthetic.
"""
import argparse
import datetime as dt
import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.request

from due_suggestions import suggest_due_date

ROOT = Path(__file__).resolve().parent
SET_PATH = ROOT / "data" / "extraction_eval_set.json"
THRESHOLD = 0.6
CATEGORIES = ("next_action", "waiting")


def load_set(path=SET_PATH, split="all"):
    cases = json.loads(Path(path).read_text(encoding="utf-8"))["cases"]
    return [c for c in cases if split == "all" or c["split"] == split]


def _norm(value):
    return re.sub(r"\s+", " ", (value or "").casefold()).strip()


def _hit(entry, text):
    return any(alt.strip() and alt.strip() in text for alt in entry.split("|"))


def keyword_score(expected, observed):
    entries = expected["keywords"]
    text = _norm(observed.get("text"))
    return sum(_hit(e, text) for e in entries) / len(entries) if entries else 0.0


def _strip_preposition(phrase):
    return re.sub(r"^(by|in|before|on|at|sometime)\s+", "", phrase)


def timing_ok(expected_phrase, observed_phrase):
    a, b = _strip_preposition(_norm(expected_phrase)), _strip_preposition(_norm(observed_phrase))
    return bool(a) and bool(b) and (a in b or b in a)


def _name_target(target):
    return bool(target) and not target.startswith(("unlinked:", "company:"))


def suggested_date(time_window, note_date):
    """The date the app's own rules (issue #20) would offer for this timing phrase, or None."""
    found = suggest_due_date(time_window, note_date) if note_date else None
    return found["date"] if found else None


def check_pair(exp, obs, note_text="", note_date=None, via=None):
    """Field-level problems for a proposal matched to an expected item.

    Issue #54: when the AI leaves the due date blank but its timing phrase is one that the app's own rules turn into
    exactly the expected date, the user gets that date with one click on the review card, so it is not counted as a
    wrong date or an unexpected timing phrase. Such an item is still reported, separately, through `via` (a list that gets one
    entry per item): "date available with one click" is not the same as "date saved"."""
    problems = []
    if obs.get("category") != exp["category"]:
        problems.append(("category", f"expected {exp['category']}, got {obs.get('category')}"))
    due = obs.get("due_date") or None
    resolved = (due is None and exp["due_date"] is not None and obs.get("time_window")
                and suggested_date(obs["time_window"], note_date) == exp["due_date"])
    if resolved and via is not None:
        via.append(exp["meaning"])
    if due != exp["due_date"] and not resolved:
        problems.append(("invented_date" if exp["due_date"] is None else "wrong_date", f"expected {exp['due_date']}, got {due}"))
    if exp["time_window"] and not timing_ok(exp["time_window"], obs.get("time_window", "")):
        in_text = _strip_preposition(_norm(exp["time_window"])) in _norm(obs.get("text"))
        problems.append(("timing_in_text_only" if in_text else "timing_lost",
                         f"expected '{exp['time_window']}' in the timing field, got '{obs.get('time_window', '')}'"))
    window = _norm(obs.get("time_window"))
    if window:
        if note_text and window not in _norm(note_text):
            problems.append(("timing_not_in_note", f"timing '{obs.get('time_window')}' does not appear in the note"))
        elif not exp["time_window"] and not resolved:
            problems.append(("timing_unexpected", f"timing '{obs.get('time_window')}' given but none was expected"))
    note = _norm(obs.get("uncertainty"))
    if exp["condition_keywords"]:
        anywhere = _norm(" ".join([obs.get("text", ""), obs.get("uncertainty", ""), obs.get("time_window", "")]))
        if not any(k in anywhere for k in exp["condition_keywords"]):
            problems.append(("condition_lost", f"condition '{exp['condition']}' not kept"))
        elif not any(k in note for k in exp["condition_keywords"]):
            problems.append(("condition_not_in_uncertainty_note", f"condition '{exp['condition']}' is not in the uncertainty note"))
    elif exp["uncertainty_expected"] and not note:
        problems.append(("uncertainty_missing", exp["uncertainty_reason"]))
    target = exp["target"]
    name = _norm(obs.get("target_name"))
    if _name_target(target):
        firsts = [_norm(alt).split()[0] for alt in target.split("|") if alt.strip()]  # any listed alternative is accepted
        # A supplied target name is judged on its own; the action text only stands in when the target is left blank.
        named = any(f in name for f in firsts) if name else any(f in _norm(obs.get("text")) for f in firsts)
        if not named:
            problems.append(("target_wrong", f"expected {target}, got '{obs.get('target_name', '')}'"))
    elif target.startswith("company:"):
        first = _norm(target.split(":", 1)[1]).split()[0]
        if name and first not in name:
            problems.append(("invented_target", f"company-level item got target '{obs.get('target_name')}'"))
    if name and note_text and name.split()[0] not in _norm(note_text):
        problems.append(("target_not_in_note", f"target '{obs.get('target_name')}' is not named in the note"))
    return problems


def score_case(case, items):
    expected = case["expected"]
    pairs = sorted(((keyword_score(e, o), i, j) for i, e in enumerate(expected) for j, o in enumerate(items)),
                   key=lambda t: (-t[0], t[1], t[2]))
    match, used = {}, set()
    for score, i, j in pairs:
        if score >= THRESHOLD and i not in match and j not in used:
            match[i] = j
            used.add(j)
    missed = [i for i in range(len(expected)) if i not in match]
    extra = [j for j in range(len(items)) if j not in used]
    reworded = []
    for i in list(missed):
        for j in list(extra):
            if keyword_score(expected[i], items[j]) > 0:
                reworded.append((i, j))
                missed.remove(i)
                extra.remove(j)
                break
    problems = []
    via = []
    for i, j in match.items():
        for kind, detail in check_pair(expected[i], items[j], case["text"], case.get("date"), via):
            problems.append({"type": kind, "item": expected[i]["meaning"], "detail": detail})
    for j, item in enumerate(items):
        if item.get("quote") and item["quote"] not in case["text"]:
            problems.append({"type": "quote_not_exact", "item": item.get("text", ""), "detail": item["quote"][:80]})
    for rule in case["must_not"]:
        for item in items:
            if item.get("category") not in CATEGORIES:
                continue  # a listed completed item is already counted as an extra; do not count it twice
            if re.search(rule["pattern"], _norm(item.get("text")), re.I):
                problems.append({"type": "must_not", "item": item.get("text", ""), "detail": rule["label"]})
    result = {
        "id": case["id"], "split": case["split"], "expected": len(expected), "observed": len(items), "matched": len(match),
        "missed": [expected[i]["meaning"] for i in missed],
        "extras": [{"text": items[j].get("text", ""), "category": items[j].get("category")} for j in extra],
        "completed_listed": sum(1 for j in extra if items[j].get("category") not in CATEGORIES),
        "reworded": [{"expected": expected[i]["meaning"], "observed": items[j].get("text", "")} for i, j in reworded],
        "problems": problems,
        "date_via_suggestion": len(via),
    }
    result["corrections"] = len(missed) + len(extra) + len(reworded) + len(problems)
    result["perfect"] = result["corrections"] == 0
    return result


def summarize(results):
    total = {"runs": len(results), "perfect_runs": sum(r["perfect"] for r in results), "expected": sum(r["expected"] for r in results),
             "matched": sum(r["matched"] for r in results), "missed": sum(len(r["missed"]) for r in results),
             "extras": sum(len(r["extras"]) for r in results), "completed_listed": sum(r["completed_listed"] for r in results),
             "reworded": sum(len(r["reworded"]) for r in results), "corrections": sum(r["corrections"] for r in results), "problems": {},
             # Not a problem and not in `corrections`: items whose blank date the app's #20 rules fill with one click (#54).
             "date_via_suggestion": sum(r.get("date_via_suggestion", 0) for r in results)}
    for r in results:
        for p in r["problems"]:
            total["problems"][p["type"]] = total["problems"].get(p["type"], 0) + 1
    return total


def perfect_items(case):
    """Proposals that exactly match the labels (used for --self-check and tests)."""
    items = []
    for e in case["expected"]:
        note = e["condition"] or (e["uncertainty_reason"] if e["uncertainty_expected"] else "")
        items.append({"text": e["meaning"], "category": e["category"], "due_date": e["due_date"], "time_window": e["time_window"],
                      "uncertainty": note, "quote": case["text"], "target_name": e["target"].split("|")[0] if _name_target(e["target"]) else ""})
    return items


def summarize_diagnostics(recorded):
    """Request metadata recorded by a live run (issue #30): failures, fallbacks, tokens, cost and latency. Numbers only."""
    calls = [run for runs in recorded.values() for run in runs]
    # A long note extracted in sections records one diagnostics block per section (issue #21); count those, not the summed block.
    diags = []
    for run in calls:
        if run.get("sections"):
            diags.extend(s["diagnostics"] for s in run["sections"] if isinstance(s.get("diagnostics"), dict))
        elif isinstance(run.get("diagnostics"), dict):
            diags.append(run["diagnostics"])
    if not diags:
        return None
    section_rows = [s for run in calls for s in run.get("sections") or []]

    def spread(values):
        values = sorted(v for v in values if isinstance(v, (int, float)))
        if not values:
            return None
        pick = lambda q: values[min(len(values) - 1, int(q * len(values)))]
        return {"n": len(values), "median": values[len(values) // 2], "p95": pick(0.95), "max": values[-1]}
    reasons = {}
    for d in diags:
        if d.get("fallback_reason"):
            reasons[d["fallback_reason"]] = reasons.get(d["fallback_reason"], 0) + 1
    providers = {}
    for d in diags:
        providers[d.get("provider") or "unknown"] = providers.get(d.get("provider") or "unknown", 0) + 1
    costs = [d["cost"] for d in diags if isinstance(d.get("cost"), (int, float))]
    return {"calls_with_diagnostics": len(diags), "calls_total": len(calls),
            "truncated_final": sum(1 for d in diags if d.get("finish_reason") == "length"),
            "truncation_retries": sum(1 for d in diags if d.get("truncation_retry")),
            "retries_that_recovered": (sum(1 for run in calls if "items" in run and not run.get("sections") and (run.get("diagnostics") or {}).get("truncation_retry"))
                                       + sum(1 for s in section_rows if s.get("status") == "ok" and (s.get("diagnostics") or {}).get("truncation_retry"))),
            "plain_json_fallbacks": sum(1 for d in diags if d.get("fallback_reason")), "fallback_reasons": reasons,
            "provider_calls": providers, "reasoning_tokens": spread([d.get("reasoning_tokens") for d in diags]),
            "completion_tokens": spread([d.get("completion_tokens") for d in diags]),
            "latency_s": spread([run.get("latency_s") for run in calls]),
            "total_cost_usd": round(sum(costs), 4) if costs else None,
            **({"sections": {"total": len(section_rows), "ok": sum(s.get("status") == "ok" for s in section_rows),
                             "failed": sum(s.get("status") == "failed" for s in section_rows),
                             "not_run": sum(s.get("status") == "not run" for s in section_rows)}} if section_rows else {})}


def http_request(port, path, payload=None, token=""):
    req = urllib.request.Request(f"http://127.0.0.1:{port}" + path, data=json.dumps(payload).encode() if payload is not None else None,
                                 headers={"Content-Type": "application/json", "X-Local-Token": token})
    try:
        # A long note is extracted in sections and can take 180 seconds plus the section still running (issue #21).
        with urllib.request.urlopen(req, timeout=330) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)
    except (TimeoutError, OSError) as exc:  # includes URLError and socket timeouts; record and carry on
        return 0, {"error": f"client error: {type(exc).__name__}"}


def extract_once(port, token, case):
    """One extraction request on one server. Returns (entry to record, HTTP status, error message)."""
    began = time.monotonic()
    status, result = http_request(port, "/api/extract", {"contact_id": "maya", "date": case["date"], "text": case["text"]}, token)
    latency = round(time.monotonic() - began, 2)
    diagnostics = result.get("diagnostics") if isinstance(result, dict) else None
    if status == 200:
        http_request(port, "/api/discard", {"draft_id": result["draft_id"]}, token)
        entry = {"items": result["items"], "model": result.get("model"), "response_mode": result.get("response_mode"),
                 "diagnostics": diagnostics, "latency_s": latency, "filtered_completed": result.get("filtered_completed", 0)}
        if result.get("sections"):  # a long note extracted section by section (issue #21): keep what happened to each section
            entry.update(sections=result["sections"], complete=result.get("complete"), warnings=result.get("warnings"))
        return entry, status, ""
    message = str(result.get("error", ""))[:120] if isinstance(result, dict) else ""
    return {"error": status, "message": message, "diagnostics": diagnostics, "latency_s": latency}, status, message


def run_live_many(cases, targets, runs, pause):
    """Run every note on every server, one request at a time. targets is [(label, port), ...] and the order they are tried in swaps
    on every request, so with two servers neither always goes first. Returns {label: (recorded, model, prompt_version)}."""
    states = {}
    for label, port in targets:
        status, state = http_request(port, "/api/state")
        if status != 200 or not state.get("ai_ready"):
            raise SystemExit(f"Blocked: no reachable server with AI configured on port {port} ({label}). Start it yourself with your key set privately.")
        states[label] = state
    recorded = {label: {} for label, _ in targets}
    turn = 0
    for case in cases:
        for label, _ in targets:
            recorded[label][case["id"]] = []
        for _ in range(runs):
            order = list(targets) if turn % 2 == 0 else list(reversed(targets))
            turn += 1
            for label, port in order:
                entry, status, message = extract_once(port, states[label]["token"], case)
                prefix = f"[{label}] " if len(targets) > 1 else ""
                if status == 200:
                    if entry.get("sections"):
                        ok = sum(s.get("status") == "ok" for s in entry["sections"])
                        print(f"{prefix}{case['id']}: sections ok {ok} of {len(entry['sections'])}, complete {entry.get('complete')}", flush=True)
                    print(f"{prefix}{case['id']}: {status}", flush=True)
                else:
                    print(f"{prefix}{case['id']}: {status} {message}", flush=True)
                recorded[label][case["id"]].append(entry)
                time.sleep(pause)
    out = {}
    for label, _ in targets:
        removed = sum(run.get("filtered_completed", 0) for runs_ in recorded[label].values() for run in runs_)
        print(f"{f'[{label}] ' if label else ''}Completed items removed by the new-extraction filter across all runs: {removed}", flush=True)
        out[label] = (recorded[label], states[label].get("model"), states[label].get("prompt_version"))
    return out


def run_live(cases, port, runs, pause):
    return run_live_many(cases, [("", port)], runs, pause)[""]


def parse_targets(ports, labels):
    """--ports 8781,8782 --labels 20b,120b -> [("20b", 8781), ("120b", 8782)]. Every port needs its own label so the files can be told apart."""
    try:
        numbers = [int(p) for p in ports.split(",") if p.strip()]
    except ValueError:
        raise SystemExit("--ports must be port numbers separated by commas, for example 8781,8782")
    names = [x.strip() for x in (labels or "").split(",") if x.strip()]
    if len(numbers) < 2:
        raise SystemExit("--ports needs at least two ports; for one server use --port")
    if len(set(numbers)) != len(numbers):
        raise SystemExit("--ports lists the same port twice")
    if len(names) != len(numbers):
        raise SystemExit("--labels must give one label per port, for example --ports 8781,8782 --labels 20b,120b")
    if len(set(names)) != len(names) or not all(re.fullmatch(r"[A-Za-z0-9._-]+", n) for n in names):
        raise SystemExit("--labels must be different from each other and use only letters, digits, dot, dash and underscore (they go in file names)")
    return list(zip(names, numbers))


def write_results(cases, recorded, model, prompt, label, split, stamp, suffix="", extra=None, save=True):
    """Score one server's recorded runs and save its results file; returns the path."""
    results, errors = [], 0
    for case in cases:
        for run in recorded.get(case["id"], []):
            if "items" in run:
                results.append(score_case(case, run["items"]))
            else:
                errors += 1
    total = summarize(results)
    tag = f"[{label}] " if suffix else ""
    for r in results:
        if not r["perfect"]:
            print(f"{tag}- {r['id']}: missed {len(r['missed'])}, extra {len(r['extras'])}, reworded {len(r['reworded'])}, problems {[p['type'] for p in r['problems']]}")
    if errors:
        print(f"{tag}WARNING: {errors} run(s) returned errors and were not scored; the totals below are incomplete.")
    print(tag + json.dumps({**total, "errors": errors}, indent=1))
    diagnostics = summarize_diagnostics(recorded)
    if diagnostics:
        print(f"{tag}Request diagnostics (issue #30):", json.dumps(diagnostics, indent=1))
    if not save:
        return None
    out = ROOT / "data" / ("extraction_eval_results_" + stamp + suffix + ".json")
    out.write_text(json.dumps({"model": model, "prompt_version": prompt, "label": label, "split": split, **(extra or {}), "summary": total,
                               "errors": errors, "diagnostics": diagnostics, "results": results, "raw_runs": recorded}, indent=1), encoding="utf-8")
    print("Saved:", out)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--split", choices=("all", "development", "test"), default="all")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--ports", help="two or more ports, for example 8781,8782: alternate between these servers request by request (needs --labels)")
    parser.add_argument("--labels", help="one label per port, in the same order, for example 20b,120b; each becomes the label and file name of that server")
    parser.add_argument("--pause", type=float, default=2.0)
    parser.add_argument("--responses")
    parser.add_argument("--ids", help="comma-separated note ids to run or score")
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--label", default="", help="short tag for a live run (for example current or low-effort), saved in the results file")
    parser.add_argument("--cases", default=str(SET_PATH))
    args = parser.parse_args()
    cases = load_set(args.cases, args.split)
    if args.ids:
        wanted = set(args.ids.split(","))
        cases = [c for c in cases if c["id"] in wanted]
    if args.ports:
        if args.self_check or args.responses or args.label:
            raise SystemExit("--ports is a live run: do not combine it with --self-check, --responses or --label (use --labels)")
        targets = parse_targets(args.ports, args.labels)
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S")
        outcome = run_live_many(cases, targets, args.runs, args.pause)
        for label, port in targets:
            recorded, model, prompt = outcome[label]
            write_results(cases, recorded, model, prompt, label, args.split, stamp, suffix="_" + label,
                          extra={"port": port, "alternating_with": [name for name, _ in targets if name != label]})
        return
    model = prompt = None
    if args.self_check:
        recorded = {c["id"]: [{"items": perfect_items(c)}] for c in cases}
    elif args.responses:
        recorded = json.loads(Path(args.responses).read_text(encoding="utf-8"))
    else:
        recorded, model, prompt = run_live(cases, args.port, args.runs, args.pause)
    if args.self_check:  # a self-check scores synthesized responses and is never saved as a results file
        write_results(cases, recorded, model, prompt, args.label, args.split, "", save=False)
        return
    write_results(cases, recorded, model, prompt, args.label, args.split, dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S"))


if __name__ == "__main__":
    main()
