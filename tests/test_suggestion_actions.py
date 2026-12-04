"""Issue #6, part B: open and waiting tracker actions as cited sources for conversation suggestions.

Retrieval, isolation and grounding are checked on a temporary database with fictional actions. Model replies are
hand-written FIXTURES (data/suggestion_cases.json, case 'with-actions'), not a live model: they show the pipeline keeps
follow-ups grounded, not how well a real model writes them. See docs/evaluation.md.
"""
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
import fixture_server

INCLUDED_FOR_MAYA = ["Wait for Maya to review my one-page pilot evaluation outline", "Send Maya a one-page example",
                     "Find out whether a role will open at Northstar", "Send Maya a thank-you note after the next call"]
EXCLUDED_FOR_MAYA = ["Thank Maya for the introduction call", "Wait for Eli to share how teams evaluate automation use cases",
                     "Ask Eli's team for the exception-handling checklist", "Email Dana my resume"]


class Base(unittest.TestCase):
    seed = True

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()
        if self.seed:
            with app.connect() as db:
                self.ids = fixture_server.seed_actions(db)

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def sources(self, contact="maya", history=True):
        with app.connect() as db:
            return app.contact_context(db, contact, history)

    def actions(self, contact="maya", history=True):
        return [s for s in self.sources(contact, history) if s["id"].startswith("action:")]

    def texts(self, sources):
        return [s["text"] for s in sources]

    def has(self, sources, phrase):
        return any(phrase in s["text"] for s in sources)

    def add_action(self, text, status="open", target=None, name="", note="maya-2", draft="fixture-actions-maya", **extra):
        columns = {"due_date": None, "evidence": "Quoted from the note.", "provenance": "ai_reviewed", "time_window": "", "uncertainty": ""}
        columns.update(extra)
        with app.connect() as db:
            if not db.execute("SELECT 1 FROM drafts WHERE id=?", (draft,)).fetchone():
                db.execute("INSERT INTO drafts VALUES(?,?,?,?)", (draft, "maya", "{}", "approved"))
            return db.execute("""INSERT INTO actions(draft_id,text,due_date,evidence,status,company_id,target_contact_id,target_name,
                                 source_note_id,provenance,actor,time_window,uncertainty) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                              (draft, text, columns["due_date"], columns["evidence"], status, "northstar", target, name, note,
                               columns["provenance"], "unclear", columns["time_window"], columns["uncertainty"])).lastrowid


class RetrievalTests(Base):
    def test_maya_gets_her_target_actions_and_unlinked_ones_from_her_notes(self):
        sources = self.actions()
        self.assertEqual(len(sources), 4)
        for phrase in INCLUDED_FOR_MAYA:
            self.assertTrue(self.has(sources, phrase), phrase)

    def test_done_other_contacts_and_other_named_targets_are_excluded(self):
        everything = json.dumps(self.sources())
        for phrase in EXCLUDED_FOR_MAYA:
            self.assertNotIn(phrase, everything)

    def test_eli_gets_only_his_own_actions(self):
        sources = self.actions("eli")
        self.assertEqual(len(sources), 2)
        self.assertTrue(self.has(sources, "Wait for Eli to share"))
        self.assertTrue(self.has(sources, "Ask Eli's team for the exception-handling checklist"))
        self.assertNotIn("Maya", " ".join(self.texts(sources)))

    def test_waiting_threads_come_first_then_newest(self):
        sources = self.actions()
        self.assertEqual([s["status"] for s in sources], ["waiting", "waiting", "open", "open"])
        self.assertEqual([s["id"] for s in sources], [f"action:{self.ids[i]}" for i in (2, 0, 3, 1)])

    def test_at_most_five_actions_and_waiting_threads_are_kept(self):
        for n in range(4):
            self.add_action(f"Extra to-do number {n}", target="maya", name="Maya Chen")
        sources = self.actions()
        self.assertEqual(len(sources), app.ACTION_SOURCE_LIMIT)
        self.assertEqual([s["status"] for s in sources].count("waiting"), 2)

    def test_actions_follow_the_history_setting(self):
        self.assertEqual([s["id"] for s in self.sources(history=False)], ["contact:maya", "company:northstar"])

    def test_unlinked_action_without_a_source_note_uses_the_drafts_contact(self):
        self.add_action("Legacy waiting thread", status="waiting", note=None)
        self.assertTrue(self.has(self.actions(), "Legacy waiting thread"))
        self.assertFalse(self.has(self.actions("eli"), "Legacy waiting thread"))

    def test_typed_target_names_must_match_the_contact(self):
        names = {"Maya": True, "maya chen": True, "Maya Chen": True, "her": False, "Dana": False, "Maya Patel": False, "": True}
        for index, (name, included) in enumerate(names.items()):
            self.add_action(f"Typed target case {index}", target=None, name=name)
            self.assertEqual(self.has(self.actions(), f"Typed target case {index}"), included, repr(name))

    def test_an_action_linked_to_another_contact_is_excluded_whatever_the_typed_name(self):
        self.add_action("Linked to Eli but named Maya", target="eli", name="Maya", note="maya-2")
        self.assertFalse(self.has(self.actions(), "Linked to Eli but named Maya"))
        self.assertTrue(self.has(self.actions("eli"), "Linked to Eli but named Maya"))

    def test_marking_an_action_done_removes_it(self):
        self.assertTrue(self.has(self.actions(), "Send Maya a one-page example"))
        app.mutate("/api/action-status", {"id": self.ids[1], "status": "done"})
        self.assertFalse(self.has(self.actions(), "Send Maya a one-page example"))
        app.mutate("/api/action-status", {"id": self.ids[1], "status": "waiting"})
        self.assertEqual(next(s for s in self.actions() if s["id"] == f"action:{self.ids[1]}")["status"], "waiting")

    def test_source_format(self):
        by_phrase = {phrase: next(s for s in self.actions() if phrase in s["text"]) for phrase in INCLUDED_FOR_MAYA}
        waiting = by_phrase["Wait for Maya to review my one-page pilot evaluation outline"]
        self.assertTrue(waiting["id"].startswith("action:"))
        self.assertEqual(waiting["status"], "waiting")
        self.assertTrue(waiting["text"].startswith("Waiting for response: Wait for Maya to review"))
        self.assertRegex(waiting["text"], r'From the note of \d{4}-\d{2}-\d{2}: "She offered to review a one-page pilot evaluation outline\."')
        self.assertRegex(waiting["date"], r"^\d{4}-\d{2}-\d{2}$")
        todo = by_phrase["Send Maya a one-page example"]
        self.assertTrue(todo["text"].startswith("To do: Send Maya a one-page example; uncertainty: No date was set."))
        manual = by_phrase["Send Maya a thank-you note after the next call"]
        self.assertTrue(manual["text"].endswith("(added manually)"))
        self.assertNotIn("From the note", manual["text"])
        self.assertNotIn("Manual addition", manual["text"])

    def test_no_doubled_full_stop_before_the_note_quote(self):
        for uncertainty, wording in (("No date was set.", "ends with a full stop"), ("Check the date", "has none"), ("Is it still pending?", "ends with a question mark")):
            with self.subTest(wording):
                self.add_action(f"Punctuation case {wording}", target="maya", name="Maya Chen", uncertainty=uncertainty)
                text = next(s["text"] for s in self.actions() if f"Punctuation case {wording}" in s["text"])
                self.assertNotIn("..", text)
                self.assertNotIn("?.", text)
                self.assertIn(uncertainty + " From the note of" if uncertainty[-1] in ".?" else uncertainty + ". From the note of", text)
        # An action wording that itself ends in a full stop is not doubled either.
        self.add_action("Wording that ends with a full stop.", target="maya", name="Maya Chen")
        self.assertNotIn("..", next(s["text"] for s in self.actions() if "Wording that ends with a full stop." in s["text"]))

    def test_timing_and_due_date_are_included_when_present(self):
        self.add_action("Timed follow-up", target="maya", name="Maya Chen", time_window="next week", due_date="2026-12-15")
        text = next(s["text"] for s in self.actions() if "Timed follow-up" in s["text"])
        self.assertIn("timing as written: next week", text)
        self.assertIn("due 2026-12-15", text)

    def test_ids_are_unique_and_prefixed(self):
        ids = [s["id"] for s in self.sources()]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(i.startswith(("contact:", "company:", "note:", "action:")) for i in ids))


class ApprovedActionTests(Base):
    seed = False

    def test_actions_approved_in_the_app_become_sources_until_marked_done(self):
        case = fixture_server.load_cases()[0]
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            draft = app.mutate("/api/extract", {"contact_id": "maya", "date": case["date"], "text": case["text"]})["draft"]
        app.mutate("/api/approve", {"draft_id": draft["id"], "items": draft["review"]})
        sources = self.actions()
        self.assertEqual([s["status"] for s in sources].count("waiting"), 2)
        self.assertTrue(self.has(sources, "Await Maya's introduction to the hiring lead"))
        self.assertTrue(self.has(sources, "Send Maya a one-page summary of my evaluation project"))
        waiting = next(s for s in sources if "Await Maya's answer about which teams run pilots" in s["text"])
        app.mutate("/api/action-status", {"id": int(waiting["id"].split(":")[1]), "status": "done"})
        self.assertFalse(self.has(self.actions(), "Await Maya's answer about which teams run pilots"))
        self.assertEqual(len(self.actions()), 2)


class GroundingTests(Base):
    def reply(self, contact="maya", history=True):
        return fixture_server.fixture_suggestions(self.sources(contact, history), "2026-12-03")

    def test_the_reply_cites_included_actions_with_exact_quotes(self):
        sources = {s["id"]: s for s in self.sources()}
        result = self.reply()
        self.assertEqual(len(result["items"]), 3)
        for item in result["items"]:
            self.assertTrue(item["source_id"].startswith("action:"), item)
            self.assertIn(item["quote"], sources[item["source_id"]]["text"])
            self.assertTrue(item["question"].endswith("?"))
        self.assertEqual(result["warnings"], [])

    def test_a_waiting_thread_produces_a_grounded_follow_up(self):
        sources = {s["id"]: s for s in self.sources()}
        cited = [sources[i["source_id"]] for i in self.reply()["items"]]
        waiting = [s for s in cited if s["status"] == "waiting"]
        self.assertTrue(waiting)
        follow_up = next(i for i in self.reply()["items"] if "outline" in i["question"])
        self.assertIn("offered", follow_up["question"])
        self.assertIn("She offered to review a one-page pilot evaluation outline.", sources[follow_up["source_id"]]["text"])

    def test_no_claim_goes_beyond_the_source(self):
        claims = re.compile(r"\b(you sent|you received|you agreed|already sent|have sent|has been sent|was sent|finished|completed|approved the role)\b")
        for item in self.reply()["items"]:
            self.assertIsNone(claims.search((item["question"] + " " + item["rationale"]).lower()), item)

    def test_the_reply_never_cites_an_excluded_action(self):
        with app.connect() as db:
            excluded = {f"action:{r['id']}" for r in db.execute("SELECT id, text FROM actions") if any(p in r["text"] for p in EXCLUDED_FOR_MAYA)}
        self.assertEqual(len(excluded), 4)
        self.assertFalse({i["source_id"] for i in self.reply()["items"]} & excluded)

    def test_unresolvable_placeholder_is_a_clear_error(self):
        items = [{"source_id": "action:~anything at all", "quote": "x", "question": "Q?", "rationale": "R"}]
        with self.assertRaises(app.Problem) as caught:
            fixture_server.resolve_action_ids(items, self.sources(history=False))
        self.assertIn("--with-actions", str(caught.exception))

    def test_other_actions_fall_back_to_the_plain_fixture_replies(self):
        with app.connect() as db:
            db.execute("DELETE FROM actions")
        self.add_action("An approved action that is not one of the seeded ones", target="maya", name="Maya Chen")
        result = self.reply()
        self.assertTrue(result["items"])
        self.assertTrue(all(i["source_id"].startswith("note:") for i in result["items"]))

    def test_the_prompt_carries_the_action_rule(self):
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": '{"items": []}'}}]}
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["system"] = json.loads(request.data)["messages"][0]["content"]
            return io.BytesIO(json.dumps(envelope).encode())

        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            app.call_llm("suggest", self.sources(), "2026-12-03")
        self.assertIn("ids starting 'action:'", captured["system"])
        self.assertIn("unless the quoted text says so", captured["system"])
        self.assertIn("never refer to an action that was not supplied", captured["system"])

    def test_suggest_endpoint_uses_actions_only_with_history_on_and_changes_nothing(self):
        def counts():
            with app.connect() as db:
                return [db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("actions", "contacts", "notes", "drafts")]

        before = counts()
        statuses = [s["status"] for s in app.state()["actions"]]
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            on = app.mutate("/api/suggest", {"contact_id": "maya", "history": True})
            off = app.mutate("/api/suggest", {"contact_id": "maya", "history": False})
        self.assertEqual(len([s for s in on["sources"] if s["id"].startswith("action:")]), 4)
        self.assertEqual([s for s in off["sources"] if s["id"].startswith("action:")], [])
        self.assertFalse(any(i["source_id"].startswith("action:") for i in off["items"]))
        self.assertEqual(counts(), before)
        self.assertEqual([s["status"] for s in app.state()["actions"]], statuses)


class FixtureSeedingTests(Base):
    def test_seed_adds_eight_fictional_actions(self):
        self.assertEqual(self.ids, list(range(1, 9)))
        with app.connect() as db:
            rows = db.execute("SELECT status, provenance, source_note_id FROM actions").fetchall()
        self.assertEqual(sorted(r["status"] for r in rows), ["done"] + ["open"] * 4 + ["waiting"] * 3)
        self.assertEqual([r["provenance"] for r in rows].count("manual"), 2)
        self.assertTrue(all(r["source_note_id"] for r in rows))

    def test_actions_flag_is_off_by_default(self):
        parser = fixture_server.make_parser()
        self.assertFalse(parser.parse_args([]).with_actions)
        self.assertTrue(parser.parse_args(["--with-actions"]).with_actions)
        self.assertEqual(parser.parse_args([]).port, 8767)

    def test_the_with_actions_case_is_in_the_case_file(self):
        case = next(c for c in fixture_server.load_suggestion_cases() if c["id"] == "with-actions")
        self.assertLessEqual(len(case["fixture_response"]["items"]), app.MAX_SUGGESTIONS)
        self.assertTrue(all(i["source_id"].startswith("action:~") for i in case["fixture_response"]["items"]))
        self.assertEqual(len(case["expected"]["actions_included"]), 4)
        self.assertEqual(len(case["expected"]["actions_excluded"]), 4)


if __name__ == "__main__":
    unittest.main()
