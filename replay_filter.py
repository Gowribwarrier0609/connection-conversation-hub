"""Replay saved, unfiltered live responses through the completed-items filter (issue #50).

Offline and free: no server, no key, no live calls. It answers a code question (does the filter
drop a real item?) that a live run cannot, because the server returns results after filtering.

    python3.12 replay_filter.py data/raw_unfiltered_20261203_pr44_runA.json

Input: a JSON file with raw_runs {note id: [{"items": [...]} or {"error": ...}]} saved before the filter.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import app
import evaluate_extraction as ev

# The carve-out as merged in #41, kept here only so the replay can show what the change recovers.
ORIGINAL = re.compile(r"\b(will|won't|shall|going to|promised|plans? to|would|might|may|if|once|unless)\b|'ll\b", re.I)


def keep(items, pattern):
    return [i for i in items if i["category"] != "completed_context" or pattern.search(i["quote"])]


def replay(raw, cases):
    totals = {"unfiltered": 0, "original filter": 0, "current filter": 0}
    lost, newly_kept = [], []
    for note_id, runs in raw.items():
        case = cases.get(note_id)
        if not case:
            continue
        for number, run in enumerate(runs, 1):
            if "error" in run:
                continue
            items = run["items"]
            views = {"unfiltered": items, "original filter": keep(items, ORIGINAL), "current filter": keep(items, app.FUTURE_PROMISE)}
            missed = {name: ev.score_case(case, view)["missed"] for name, view in views.items()}
            for name in totals:
                totals[name] += len(missed[name])
            lost += [(note_id, number, m) for m in missed["current filter"] if m not in missed["unfiltered"]]
            for item in items:
                if item["category"] == "completed_context" and app.FUTURE_PROMISE.search(item["quote"]) and not ORIGINAL.search(item["quote"]):
                    newly_kept.append((note_id, number, item["quote"]))
    return totals, lost, newly_kept


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("raw_runs")
    args = parser.parse_args()
    data = json.loads(Path(args.raw_runs).read_text(encoding="utf-8"))
    raw = data.get("raw_runs", data)
    totals, lost, newly_kept = replay(raw, {c["id"]: c for c in ev.load_set()})
    print("Missed expected items across the saved runs:", json.dumps(totals))
    print(f"Real items the current filter still removes: {len(lost)}")
    for note_id, number, text in lost:
        print(f"  {note_id} run {number}: {text}")
    print(f"Completed items kept by the current rule but removed by the original ({len(newly_kept)}):")
    for note_id, number, quote in newly_kept:
        print(f"  {note_id} run {number}: {quote}")


if __name__ == "__main__":
    sys.exit(main())
