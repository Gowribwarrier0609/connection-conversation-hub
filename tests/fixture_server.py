"""Browser-testing helper: run the real app with recorded stand-in AI replies. No key, no network, no quota.

    py -3.12 tests/fixture_server.py [--port 8767]

Extraction returns the hand-written 'fixture_response' for the held-out notes in data/heldout_cases.json,
and conversation suggestions for Maya Chen come from data/suggestion_cases.json (history on or off),
all passed through the app's real validation. It is NOT a live model, so it shows how proposals are displayed,
reviewed and approved, not how well a model extracts them. Data lives in a temporary database that is
deleted on exit; your real data/local.sqlite3 is never opened. The unit tests reuse fixture_llm().
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app

CASES_PATH = app.ROOT / "data" / "heldout_cases.json"
SUGGESTION_CASES_PATH = app.ROOT / "data" / "suggestion_cases.json"
MODEL_LABEL = "fixture (recorded stand-in, not a live model)"


def load_cases():
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))["cases"]


def load_suggestion_cases():
    return json.loads(SUGGESTION_CASES_PATH.read_text(encoding="utf-8"))["cases"]


def fixture_suggestions(sources, reference_date):
    """Stand-in suggestions for Maya: the 'with-history' reply if notes were supplied, otherwise 'without-history'."""
    ids = [s["id"] for s in sources]
    if ids[:1] != ["contact:maya"]:
        raise app.Problem("The fixture server only has suggestions for Maya Chen. Select Maya.", 400)
    key = "with-history" if any(i.startswith("note:") for i in ids) else "without-history"
    result = copy.deepcopy(next(c for c in load_suggestion_cases() if c["id"] == key)["fixture_response"])
    result["items"] = app.validate_output("suggest", result, sources, reference_date)
    return {**result, "warnings": app.item_warnings(result["items"]), "model": MODEL_LABEL, "mode": "fixture",
            "seconds": 0, "attempts": 1, "response_mode": "fixture"}


def fixture_llm(kind, sources, reference_date):
    """Drop-in replacement for app.call_llm that never touches the network."""
    if kind == "suggest":
        return fixture_suggestions(sources, reference_date)
    note = next(s for s in sources if s["id"] == "input")
    for case in load_cases():
        if app.normalized(case["text"]) == app.normalized(note["text"]):
            result = copy.deepcopy(case["fixture_response"])
            # Same checks as a live reply: exact quotes, supported dates, actor and timing rules.
            result["items"] = app.validate_output("extract", result, sources, reference_date)
            return {**result, "model": MODEL_LABEL, "mode": "fixture", "seconds": 0, "attempts": 1,
                    "response_mode": "fixture"}
    raise app.Problem("The fixture server only knows the held-out notes in data/heldout_cases.json. "
                      "Paste one of those notes exactly as written, or use manual capture.", 400)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8767)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        app.DB = Path(temp) / "fixture.sqlite3"
        app.call_llm = fixture_llm
        # Only so the UI enables the AI buttons. call_llm is replaced above, so this value is never sent anywhere.
        os.environ["OPENROUTER_API_KEY"] = "fixture-server-not-a-real-key"
        app.initialize()
        server = app.ThreadingHTTPServer(("127.0.0.1", args.port), app.Handler)
        print(f"FIXTURE SERVER (no live AI): http://127.0.0.1:{args.port}", flush=True)
        print("Temporary database, deleted on exit. Paste a note from data/heldout_cases.json, or select Maya and suggest topics. Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


if __name__ == "__main__":
    main()
