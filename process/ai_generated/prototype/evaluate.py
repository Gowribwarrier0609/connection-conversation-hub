"""Run real AI on held-out synthetic cases; no fabricated accuracy metric."""
import json
from pathlib import Path
import datetime as dt
import app


def main():
    output = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "model": app.MODEL,
              "kind": "live AI evaluation", "extraction": [], "suggestions": [],
              "interpretation": "Human semantic scoring required; exact evidence checks are not proof of correctness."}
    cases = json.loads((app.ROOT / "data/evaluation_cases.json").read_text())["cases"]
    if not app.os.environ.get("GROQ_API_KEY"):
        output["status"] = "not run: GROQ_API_KEY unavailable; no inference calls made"
    else:
        output["status"] = "attempted; inspect individual failures and score outputs manually"
        for case in cases:
            record = {"case": case}
            try:
                record["result"] = app.call_llm("extract", [{"id": "input", "text": case["text"]}], case["date"])
            except app.Problem as exc:
                record["error"] = str(exc)
            output["extraction"].append(record)
        app.initialize()
        for history in [False, True]:
            with app.connect() as db:
                sources = app.contact_context(db, "maya", history)
            record = {"history": history, "sources": sources}
            try:
                record["result"] = app.call_llm("suggest", sources, dt.date.today().isoformat())
            except app.Problem as exc:
                record["error"] = str(exc)
            output["suggestions"].append(record)
    destination = app.ROOT / "data" / ("evaluation_" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%f") + ".json")
    destination.write_text(json.dumps(output, indent=2))
    print(output["status"])
    print("Saved:", destination)


if __name__ == "__main__":
    main()
