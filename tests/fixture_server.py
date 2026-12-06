"""Browser-testing helper: run the real app with recorded stand-in AI replies. No key, no network, no quota.

    py -3.12 tests/fixture_server.py [--port 8767] [--with-actions] [--with-sent-claim] [--with-long-history]
                                           [--with-avoid-topic] [--with-variety]
                                           [--with-long-notes [--fail-section N[,N]]] [--print-long-note]

Extraction returns the hand-written 'fixture_response' for the held-out notes in data/heldout_cases.json,
and conversation suggestions for Maya Chen come from data/suggestion_cases.json (history on or off),
all passed through the app's real validation. With --with-actions the temporary database also gets fictional tracker
actions for Maya and Eli, so suggestions can follow up on open and waiting actions. With --with-long-history it adds the
fictional contact Priya Nair with nine notes, so older notes can be retrieved (issue #22). With --with-avoid-topic it adds the
fictional contact Noor Haddad, whose note asks not to raise a topic, to try the 'do not raise' list (issue #6, part C). With --with-variety it adds the fictional contacts Jordan Lee and Sam Ortiz, whose
stand-in replies show question kinds and the same-kind note (issue #6, part E). It is NOT a live model, so it shows how proposals are displayed,
reviewed and approved, not how well a model extracts them. With --with-long-notes the long fictional note in
data/long_note_cases.json is extracted section by section from per-section stand-in replies (issue #21); --fail-section makes the
listed sections time out, and --print-long-note prints the note so it can be pasted. Data lives in a temporary database that is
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

# Fictional tracker actions seeded by --with-actions:
# (status, linked target contact, typed target name, source note, provenance, text, note quote, uncertainty)
MANUAL_EVIDENCE = "Manual addition during user review; not extracted by AI."
FIXTURE_ACTIONS = [
    ("waiting", "maya", "Maya Chen", "maya-1", "ai_reviewed", "Wait for Maya to review my one-page pilot evaluation outline",
     "She offered to review a one-page pilot evaluation outline.", ""),
    ("open", "maya", "Maya Chen", "maya-2", "ai_reviewed", "Send Maya a one-page example",
     "I agreed to send a one-page example after our call, but we did not set a date.", "No date was set."),
    ("waiting", None, "", "maya-2", "ai_reviewed", "Find out whether a role will open at Northstar",
     "Maya said headcount is uncertain, so I should not assume a role is approved.", ""),
    ("open", "maya", "Maya Chen", "maya-2", "manual", "Send Maya a thank-you note after the next call", MANUAL_EVIDENCE, ""),
    ("done", "maya", "Maya Chen", "maya-1", "manual", "Thank Maya for the introduction call", MANUAL_EVIDENCE, ""),
    ("waiting", "eli", "Eli Brooks", "eli-1", "ai_reviewed", "Wait for Eli to share how teams evaluate automation use cases",
     "We exchanged perspectives on evaluation.", ""),
    ("open", None, "", "eli-1", "ai_reviewed", "Ask Eli's team for the exception-handling checklist",
     "Eli said operations teams find exception handling harder than happy-path demos.", ""),
    ("open", None, "Dana", "maya-2", "ai_reviewed", "Email Dana my resume",
     "We discussed how my consulting background could help scope pilot evaluations.", ""),
]
ACTION_NOTE_CONTACT = {"maya-1": "maya", "maya-2": "maya", "eli-1": "eli"}

# Fictional contact for --with-long-history (issue #22): nine notes, oldest first, as (days before today, text).
# The two oldest relevant notes fall outside the newest six: priya-2 holds a promise that has a waiting tracker action,
# priya-3 holds a promise with no tracker action, and priya-1 is unrelated. Priya works at the same company as Maya, so
# Maya's notes are there to prove that a colleague's notes stay out.
PRIYA = ("priya", "northstar", "Priya Nair", "Director of Analytics", "Interested in how pilot results reach leadership")
PRIYA_NOTES = [
    (150, "Priya mentioned she is travelling to a conference abroad in the autumn and will have limited availability."),
    (130, "Priya said she would introduce me to her analytics lead after the summer, once her team's planning settles. No date was agreed."),
    (100, "Priya asked me to send my pilot report template for leadership. I said I would share it, but we did not set a date."),
    (80, "We talked about how her team reports pilot results to senior staff. She prefers a one-page summary."),
    (60, "Priya described how pilot results are reviewed each quarter by an operations group."),
    (45, "She asked whether I had seen the new dashboard her team built for pilot reporting."),
    (30, "Priya said her team is evaluating two vendors for pilot reporting and will decide next month."),
    (20, "We discussed what makes a pilot report useful to leadership. Priya wants fewer charts and clearer decisions."),
    (10, "Priya said the vendor decision moved to next quarter. She will let me know when it is final."),
]
PRIYA_ACTION = ("Wait for Priya to introduce me to her analytics lead", "Priya said she would introduce me to her analytics lead after the summer",
                "No date was agreed.")

# Set by --with-sent-claim: serve the stand-in reply whose first question says "the outline I sent" (a claim its source does not state),
# so the browser shows the review warning. The normal 'with-actions' reply is untouched.
SENT_CLAIM_REPLY = False


# Fictional contact for --with-avoid-topic (issue #6, part C): her second note asks the student not to raise one topic.
# Mark "migration delay" for her, then suggest topics. The stand-in model deliberately IGNORES the rule (its reply for Noor
# always includes a question about the delay), so the browser shows the safety net: that question is left out with a notice.
NOOR = ("noor", "harbor", "Noor Haddad", "Engineering Manager", "Interested in how teams plan migrations")
NOOR_NOTES = [
    (30, "Noor described how her team plans migrations in quarterly waves and reviews risks with the operations group."),
    (14, "Noor asked me not to bring up the platform migration delay with anyone on her team. She also said her team is hiring two engineers and would like a short summary of my project."),
]

# Set by --with-long-notes (issue #21): extract the long note in data/long_note_cases.json section by section.
# FAIL_SECTIONS (1-based, set by --fail-section) are answered with a provider timeout, to show partial results.
LONG_NOTES = False
FAIL_SECTIONS = set()
LONG_NOTES_PATH = app.ROOT / "data" / "long_note_cases.json"


def load_long_cases():
    return json.loads(LONG_NOTES_PATH.read_text(encoding="utf-8"))["cases"]


def long_note_reply(note_text, sources, reference_date):
    """The stand-in reply for one section of a long fictional note, or None if this text is not one of its sections."""
    for case in load_long_cases():
        replies = {s["label"]: s["fixture_response"] for s in case["sections"]}
        for number, section in enumerate(app.split_note(case["text"]), start=1):
            if app.normalized(section["text"]) == app.normalized(note_text) and section["label"] in replies:
                if number in FAIL_SECTIONS:
                    raise app.Problem(app.connection_error(TimeoutError()), 502)
                result = copy.deepcopy(replies[section["label"]])
                result["items"] = app.validate_output("extract", result, sources, reference_date)
                return {**result, "model": MODEL_LABEL, "mode": "fixture", "seconds": 0, "attempts": 1,
                        "response_mode": "fixture"}
    return None


# Fictional contacts for --with-variety (issue #6, part E), both at Northstar. Jordan's stand-in reply with notes mixes three kinds of
# question from three sources; with history off it has two questions of the one kind the details support. Sam's stand-in is a model that
# IGNORES the variety rule (three follow-ups), so the browser shows the soft same-kind note; with history off it has two questions.
JORDAN = ("jordan", "northstar", "Jordan Lee", "Operations analyst", "Fictional alum. Interested in process mapping and in teaching junior analysts.")
JORDAN_NOTES = [
    (40, "Jordan walked me through how Northstar maps a manual process before a pilot. He mentors junior analysts on Thursdays."),
    (12, "Jordan said the process-mapping workshop was moved to January, so he cannot confirm a date yet. He offered to introduce me to the pilot lead once the workshop is done."),
]
SAM = ("sam", "northstar", "Sam Ortiz", "Program manager", "Fictional alum. Interested in how teams document decisions.")
SAM_NOTES = [
    (30, "Sam said he would send me the decision-log template his team uses. We did not agree on a date."),
    (9, "Sam offered to look at my one-page summary once I send it. He asked me to remind him in two weeks."),
]


def load_cases():
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))["cases"]


def load_suggestion_cases():
    return json.loads(SUGGESTION_CASES_PATH.read_text(encoding="utf-8"))["cases"]


def seed_actions(db):
    """Insert the fictional tracker actions (approved drafts for Maya and Eli plus FIXTURE_ACTIONS). Returns their ids."""
    for contact in ("maya", "eli"):
        db.execute("INSERT INTO drafts VALUES(?,?,?,?)", (f"fixture-actions-{contact}", contact, "{}", "approved"))
    ids = []
    for status, target, name, note, provenance, text, evidence, uncertainty in FIXTURE_ACTIONS:
        source = ACTION_NOTE_CONTACT[note]
        company = db.execute("SELECT company_id FROM contacts WHERE id=?", (source,)).fetchone()[0]
        cursor = db.execute("""INSERT INTO actions(draft_id,text,due_date,evidence,status,company_id,target_contact_id,target_name,
                               source_note_id,provenance,actor,time_window,uncertainty) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (f"fixture-actions-{source}", text, None, evidence, status, company, target, name, note, provenance,
                             "unclear", "", uncertainty))
        ids.append(cursor.lastrowid)
    return ids


def seed_long_history(db, today=None):
    """Insert Priya Nair, her nine notes and one waiting action whose source note is her second-oldest note (priya-2)."""
    import datetime as dt
    today = today or dt.date.today()
    db.execute("INSERT INTO contacts VALUES(?,?,?,?,?)", PRIYA)
    for number, (days, note_text) in enumerate(PRIYA_NOTES, start=1):
        note_id = f"priya-{number}"
        db.execute("INSERT INTO notes VALUES(?,?,?,?)", (note_id, "priya", (today - dt.timedelta(days=days)).isoformat(), note_text))
        db.execute("INSERT INTO note_metadata VALUES(?,?)", (note_id, 1))
    db.execute("INSERT INTO drafts VALUES(?,?,?,?)", ("fixture-actions-priya", "priya", "{}", "approved"))
    text, evidence, uncertainty = PRIYA_ACTION
    cursor = db.execute("""INSERT INTO actions(draft_id,text,due_date,evidence,status,company_id,target_contact_id,target_name,
                           source_note_id,provenance,actor,time_window,uncertainty) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        ("fixture-actions-priya", text, None, evidence, "waiting", "northstar", "priya", "Priya Nair",
                         "priya-2", "ai_reviewed", "unclear", "", uncertainty))
    return cursor.lastrowid


def seed_avoid_topic(db, today=None):
    """Insert the fictional contact Noor Haddad (company Harbor Analytics) and two notes. No action and no avoid topic is created."""
    import datetime as dt
    today = today or dt.date.today()
    db.execute("INSERT INTO contacts VALUES(?,?,?,?,?)", NOOR)
    for number, (days, note_text) in enumerate(NOOR_NOTES, start=1):
        db.execute("INSERT INTO notes VALUES(?,?,?,?)", (f"noor-{number}", "noor", (today - dt.timedelta(days=days)).isoformat(), note_text))
        db.execute("INSERT INTO note_metadata VALUES(?,?)", (f"noor-{number}", 1))


def seed_variety(db, today=None):
    """Insert the fictional contacts Jordan Lee and Sam Ortiz with two notes each. No action and no avoid topic is created."""
    import datetime as dt
    today = today or dt.date.today()
    for contact, notes in ((JORDAN, JORDAN_NOTES), (SAM, SAM_NOTES)):
        db.execute("INSERT INTO contacts VALUES(?,?,?,?,?)", contact)
        for number, (days, note_text) in enumerate(notes, start=1):
            note_id = f"{contact[0]}-{number}"
            db.execute("INSERT INTO notes VALUES(?,?,?,?)", (note_id, contact[0], (today - dt.timedelta(days=days)).isoformat(), note_text))
            db.execute("INSERT INTO note_metadata VALUES(?,?)", (note_id, 1))


def resolve_action_ids(items, sources):
    """Replace a placeholder source id 'action:~<text>' with the id of the action source whose text contains <text>."""
    for item in items:
        if item["source_id"].startswith("action:~"):
            wanted = item["source_id"][len("action:~"):].casefold()
            match = next((s for s in sources if s["id"].startswith("action:") and wanted in s["text"].casefold()), None)
            if match is None:
                raise app.Problem("This fixture reply needs a tracker action that is not there. Start the fixture server with --with-actions.", 400)
            item["source_id"] = match["id"]
    return items


def finish_suggestions(result, sources, reference_date, avoid_topics, purpose=None):
    """Same checks as a live reply, including dropping a question that mentions a marked topic (and saying so) and the same-kind note."""
    result["items"] = app.validate_output("suggest", result, sources, reference_date, avoid_topics)
    warnings = app.item_warnings(result["items"]) + app.avoid_warnings(result.pop("avoided", [])) + app.variety_warnings(result["items"], purpose)
    return {**result, "warnings": warnings, "model": MODEL_LABEL, "mode": "fixture",
            "seconds": 0, "attempts": 1, "response_mode": "fixture"}


def fixture_suggestions(sources, reference_date, avoid_topics=(), purpose=None):
    """Stand-in suggestions for Maya: the 'with-actions' reply when the seeded actions are among the sources, else the
    'with-history' reply if notes were supplied, otherwise 'without-history'."""
    ids = [s["id"] for s in sources]
    if ids[:1] not in (["contact:maya"], ["contact:priya"], ["contact:noor"], ["contact:jordan"], ["contact:sam"]):
        raise app.Problem("The fixture server only has suggestions for Maya Chen (and Priya Nair with --with-long-history, Noor Haddad with --with-avoid-topic, Jordan Lee and Sam Ortiz with --with-variety). Select Maya.", 400)
    cases = {c["id"]: c for c in load_suggestion_cases()}
    result = None
    if purpose:
        # Issue #6, part D: one stand-in reply per purpose, with and without notes, for Maya only.
        if ids[0] != "contact:maya":
            raise app.Problem("The fixture server has purpose replies only for Maya Chen. Select Maya.", 400)
        has_notes = any(i.startswith("note:") for i in ids)
        key = {"get_to_know": "purpose-get-to-know", "follow_up": "purpose-follow-up", "role": "purpose-role"}[purpose] + ("" if has_notes else "-history-off")
        return finish_suggestions(copy.deepcopy(cases[key]["fixture_response"]), sources, reference_date, avoid_topics, purpose)
    if ids[0] == "contact:noor":
        # Issue #6, part C: with notes, the reply of a model that ignores the do-not-raise rule; without notes, details only.
        key = "avoid-ignoring" if any(i.startswith("note:") for i in ids) else "avoid-details-only"
        return finish_suggestions(copy.deepcopy(cases[key]["fixture_response"]), sources, reference_date, avoid_topics)
    if ids[0] in ("contact:jordan", "contact:sam"):
        # Issue #6, part E (--with-variety): Jordan's reply mixes kinds, Sam's repeats one kind; each has a details-only reply with history off.
        has_notes = any(i.startswith("note:") for i in ids)
        key = {"contact:jordan": ("variety-mixed", "variety-sparse"), "contact:sam": ("variety-same-kind", "variety-same-kind-history-off")}[ids[0]][0 if has_notes else 1]
        return finish_suggestions(copy.deepcopy(cases[key]["fixture_response"]), sources, reference_date, avoid_topics)
    if ids[0] == "contact:priya":
        # Issue #22: no notes or actions (history off) -> details only; retrieved older notes (a source carries a reason) ->
        # the new-rule reply; otherwise the latest-six reply.
        if not any(i.startswith(("note:", "action:")) for i in ids):
            key = "long-history-off"
        else:
            key = "long-history-retrieval" if any("reason" in s for s in sources) else "long-history-baseline"
        result = copy.deepcopy(cases[key]["fixture_response"])
        resolve_action_ids(result["items"], sources)
        return finish_suggestions(result, sources, reference_date, avoid_topics)
    if any(i.startswith("action:") for i in ids):
        candidate = copy.deepcopy(cases["with-actions-sent-claim" if SENT_CLAIM_REPLY else "with-actions"]["fixture_response"])
        try:
            resolve_action_ids(candidate["items"], sources)
            result = candidate
        except app.Problem:
            result = None  # there are actions, but not the seeded ones: use the plain replies
    if result is None:
        key = "with-history" if any(i.startswith("note:") for i in ids) else "without-history"
        result = copy.deepcopy(cases[key]["fixture_response"])
    return finish_suggestions(result, sources, reference_date, avoid_topics)


def fixture_llm(kind, sources, reference_date, avoid_topics=(), purpose=None):
    """Drop-in replacement for app.call_llm that never touches the network."""
    if kind == "suggest":
        return fixture_suggestions(sources, reference_date, avoid_topics, purpose)
    note = next(s for s in sources if s["id"] == "input")
    if LONG_NOTES:
        reply = long_note_reply(note["text"], sources, reference_date)
        if reply is not None:
            return reply
    for case in load_cases():
        if app.normalized(case["text"]) == app.normalized(note["text"]):
            result = copy.deepcopy(case["fixture_response"])
            # Same checks as a live reply: exact quotes, supported dates, actor and timing rules.
            result["items"] = app.validate_output("extract", result, sources, reference_date)
            return {**result, "model": MODEL_LABEL, "mode": "fixture", "seconds": 0, "attempts": 1,
                    "response_mode": "fixture"}
    raise app.Problem("The fixture server only knows the held-out notes in data/heldout_cases.json. "
                      "Paste one of those notes exactly as written, or use manual capture.", 400)


def make_parser():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--with-actions", action="store_true",
                        help="seed fictional tracker actions for Maya and Eli (for open-action suggestions)")
    parser.add_argument("--with-long-history", action="store_true",
                        help="seed the fictional contact Priya Nair with nine notes and a waiting action (for older-note retrieval)")
    parser.add_argument("--with-variety", action="store_true",
                        help="seed the fictional contacts Jordan Lee and Sam Ortiz (for question kinds and the same-kind note)")
    parser.add_argument("--with-avoid-topic", action="store_true",
                        help="seed the fictional contact Noor Haddad, whose note asks not to raise a topic (for the do-not-raise list)")
    parser.add_argument("--with-sent-claim", action="store_true",
                        help="with --with-actions: serve a stand-in reply that says 'the outline I sent', to see the review warning")
    parser.add_argument("--with-long-notes", action="store_true",
                        help="extract the long fictional note (see --print-long-note) section by section from stand-in replies")
    parser.add_argument("--fail-section", default="",
                        help="with --with-long-notes: comma-separated section numbers (1-based) that time out, for example 4 or 3,4")
    parser.add_argument("--print-long-note", action="store_true",
                        help="print the long fictional note so it can be pasted into the app, then exit")
    return parser


def main():
    parser = make_parser()
    args = parser.parse_args()
    if args.with_sent_claim and not args.with_actions:
        parser.error("--with-sent-claim needs --with-actions")
    if args.print_long_note:
        print(load_long_cases()[0]["text"])
        return
    if args.fail_section and not args.with_long_notes:
        parser.error("--fail-section needs --with-long-notes")
    try:
        failing = {int(n) for n in args.fail_section.split(",") if n.strip()}
    except ValueError:
        parser.error("--fail-section takes section numbers such as 4 or 3,4")
    global SENT_CLAIM_REPLY, LONG_NOTES, FAIL_SECTIONS
    SENT_CLAIM_REPLY = args.with_sent_claim
    LONG_NOTES, FAIL_SECTIONS = args.with_long_notes, failing
    with tempfile.TemporaryDirectory() as temp:
        app.DB = Path(temp) / "fixture.sqlite3"
        app.call_llm = fixture_llm
        # Only so the UI enables the AI buttons. call_llm is replaced above, so this value is never sent anywhere.
        os.environ["OPENROUTER_API_KEY"] = "fixture-server-not-a-real-key"
        app.initialize()
        if args.with_actions:
            with app.connect() as db:
                seed_actions(db)
        if args.with_long_history:
            with app.connect() as db:
                seed_long_history(db)
        if args.with_avoid_topic:
            with app.connect() as db:
                seed_avoid_topic(db)
        if args.with_variety:
            with app.connect() as db:
                seed_variety(db)
        server = app.ThreadingHTTPServer(("127.0.0.1", args.port), app.Handler)
        print(f"FIXTURE SERVER (no live AI): http://127.0.0.1:{args.port}", flush=True)
        print("Temporary database, deleted on exit. Paste a note from data/heldout_cases.json, or select Maya and suggest topics. Ctrl+C to stop.", flush=True)
        if args.with_actions:
            print("Seeded 8 fictional tracker actions for Maya and Eli (--with-actions).", flush=True)
        if args.with_long_history:
            print("Seeded the fictional contact Priya Nair with 9 notes and 1 waiting action (--with-long-history).", flush=True)
        if args.with_variety:
            print("Seeded the fictional contacts Jordan Lee and Sam Ortiz with 2 notes each (--with-variety).", flush=True)
        if args.with_sent_claim:
            print("Maya's suggestions with history on include 'the outline I sent': expect a review warning (--with-sent-claim).", flush=True)
        if args.with_avoid_topic:
            print("Seeded the fictional contact Noor Haddad with 2 notes (--with-avoid-topic). Mark 'migration delay' as do not raise for her.", flush=True)
        if args.with_long_notes:
            print("Long-note stand-ins on (--with-long-notes): paste the note printed by --print-long-note, dated 2026-12-01 or earlier"
                  + (f"; sections {sorted(failing)} will time out." if failing else "."), flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


if __name__ == "__main__":
    main()
