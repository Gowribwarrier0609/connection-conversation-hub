"""Issue #22: retrieving relevant older notes beyond the newest six, and showing why each was used.

Checked on a temporary database with the fictional contact Priya Nair (tests/fixture_server.py, --with-long-history).
Model replies are hand-written FIXTURES (data/suggestion_cases.json, cases 'long-history-baseline' and
'long-history-retrieval'), not a live model: they show the pipeline keeps older-note questions grounded, not how well a
real model writes them. See docs/evaluation.md.
"""
import datetime as dt
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
import fixture_server

TODAY = dt.date(2026, 12, 4)
NEWEST_SIX = [f"note:priya-{n}" for n in (9, 8, 7, 6, 5, 4)]


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()
        with app.connect() as db:
            self.action_id = fixture_server.seed_long_history(db, TODAY)

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def sources(self, contact="priya", history=True, older_notes=True):
        with app.connect() as db:
            return app.contact_context(db, contact, history, older_notes)

    def ids(self, sources):
        return [s["id"] for s in sources]

    def reasons(self, sources):
        return {s["id"]: s["reason"] for s in sources if "reason" in s}

    def add_note(self, note_id, contact, date, text, conversation=True):
        with app.connect() as db:
            db.execute("INSERT INTO notes VALUES(?,?,?,?)", (note_id, contact, date, text))
            db.execute("INSERT INTO note_metadata VALUES(?,?)", (note_id, int(conversation)))


class RetrievalRuleTests(Base):
    def test_the_baseline_uses_only_the_newest_six_notes(self):
        baseline = self.ids(self.sources(older_notes=False))
        self.assertEqual([i for i in baseline if i.startswith("note:")], NEWEST_SIX)
        for old in ("note:priya-3", "note:priya-2", "note:priya-1"):
            self.assertNotIn(old, baseline)

    def test_an_old_promise_with_a_waiting_action_is_included_with_its_reason(self):
        sources = self.sources()
        self.assertIn("note:priya-2", self.ids(sources))
        reason = self.reasons(sources)["note:priya-2"]
        self.assertEqual(reason, 'Source of your waiting action: "Wait for Priya to introduce me to her analytics lead"')

    def test_an_old_note_sharing_words_with_recent_notes_is_included_with_the_words(self):
        reason = self.reasons(self.sources())["note:priya-3"]
        self.assertEqual(reason, "Shares the words leadership, pilot, report with your recent notes or open actions")

    def test_an_unrelated_old_note_is_left_out(self):
        self.assertNotIn("note:priya-1", self.ids(self.sources()))

    def test_extras_follow_the_newest_six_and_come_before_the_actions(self):
        ids = self.ids(self.sources())
        self.assertEqual(ids[:2], ["contact:priya", "company:northstar"])
        self.assertEqual(ids[2:8], NEWEST_SIX)
        self.assertEqual(ids[8:10], ["note:priya-2", "note:priya-3"])
        self.assertTrue(ids[10].startswith("action:"))
        self.assertEqual(len(ids), 11)

    def test_recent_notes_and_details_carry_no_reason(self):
        for source in self.sources():
            if source["id"] in NEWEST_SIX + ["contact:priya", "company:northstar"] or source["id"].startswith("action:"):
                self.assertNotIn("reason", source)

    def test_a_done_action_does_not_pull_its_note_back(self):
        with app.connect() as db:
            db.execute("UPDATE actions SET status='done' WHERE id=?", (self.action_id,))
        sources = self.sources()
        self.assertNotIn("note:priya-2", self.ids(sources))
        self.assertIn("note:priya-3", self.ids(sources))

    def test_history_off_uses_no_notes_and_no_older_notes(self):
        self.assertEqual(self.ids(self.sources(history=False)), ["contact:priya", "company:northstar"])

    def test_a_note_marked_as_not_a_conversation_is_never_retrieved(self):
        with app.connect() as db:
            db.execute("UPDATE note_metadata SET is_conversation=0 WHERE note_id='priya-3'")
        self.assertNotIn("note:priya-3", self.ids(self.sources()))

    def test_the_choice_is_deterministic(self):
        self.assertEqual(self.sources(), self.sources())


class SixOrFewerNotesTests(Base):
    def test_exactly_six_notes_behave_as_before(self):
        with app.connect() as db:
            db.execute("DELETE FROM actions WHERE draft_id='fixture-actions-priya'")
            db.execute("DELETE FROM note_metadata WHERE note_id IN ('priya-1','priya-2','priya-3')")
            db.execute("DELETE FROM notes WHERE id IN ('priya-1','priya-2','priya-3')")
        with_rule, without_rule = self.sources(), self.sources(older_notes=False)
        self.assertEqual(with_rule, without_rule)
        self.assertEqual([i for i in self.ids(with_rule) if i.startswith("note:")], NEWEST_SIX)
        self.assertFalse(any("reason" in s for s in with_rule))

    def test_the_seeded_contacts_are_unchanged(self):
        for contact in ("maya", "eli", "samira"):
            with self.subTest(contact=contact):
                self.assertEqual(self.sources(contact), self.sources(contact, older_notes=False))
                self.assertFalse(any("reason" in s for s in self.sources(contact)))


class CapAndBudgetTests(Base):
    def add_matching_old_notes(self, count):
        for n in range(count):
            self.add_note(f"extra-{n}", "priya", f"2026-0{n + 1}-02", f"Pilot report leadership vendor decision quarter dashboard {n}.")

    def test_at_most_three_older_notes_are_added(self):
        self.add_matching_old_notes(5)
        sources = self.sources()
        extras = self.reasons(sources)
        self.assertEqual(len(extras), app.OLDER_NOTE_LIMIT)
        self.assertEqual(app.OLDER_NOTE_LIMIT, 3)
        self.assertEqual(app.NEWEST_NOTES, 6)
        self.assertIn("note:priya-2", extras, "the note behind a waiting action comes first")

    def test_the_character_budget_limits_the_older_notes(self):
        newest = [s for s in self.sources(older_notes=False) if s["id"] in NEWEST_SIX]
        used = sum(len(s["text"]) for s in newest)
        promise = next(s for s in self.sources() if s["id"] == "note:priya-2")
        with patch.object(app, "NOTE_CHAR_BUDGET", used + len(promise["text"])):
            extras = self.reasons(self.sources())
        self.assertEqual(list(extras), ["note:priya-2"])
        with patch.object(app, "NOTE_CHAR_BUDGET", used):
            sources = self.sources()
        self.assertEqual(self.reasons(sources), {})
        self.assertEqual([i for i in self.ids(sources) if i.startswith("note:")], NEWEST_SIX, "the newest six are always kept")
        self.assertEqual(app.NOTE_CHAR_BUDGET, 12000)

    def test_two_shared_words_are_not_enough(self):
        self.add_note("two-words", "priya", "2026-01-02", "Pilot leadership only.")
        self.assertNotIn("note:two-words", self.ids(self.sources()))
        self.assertEqual(app.KEYWORD_MIN_SHARED, 3)

    def test_the_contacts_own_name_does_not_count_as_a_shared_word(self):
        self.add_note("names", "priya", "2026-01-03", "Priya Nair Priya Nair Nair Priya.")
        self.assertNotIn("note:names", self.ids(self.sources()))


class PrivacyTests(Base):
    def test_other_contacts_notes_never_appear_even_when_they_match_the_words(self):
        self.add_note("maya-old", "maya", "2026-01-04", "Pilot report leadership vendor decision quarter dashboard.")
        for note in self.ids(self.sources("priya")):
            self.assertFalse(note.startswith("note:maya") or note == "note:maya-old", note)
        self.assertTrue(all(i.startswith("note:priya-") or not i.startswith("note:") for i in self.ids(self.sources("priya"))))

    def test_priya_notes_never_appear_in_a_colleagues_context(self):
        for contact in ("maya", "eli"):
            self.assertFalse(any(i.startswith("note:priya") for i in self.ids(self.sources(contact))))
            self.assertFalse(any(i.startswith("action:") and str(self.action_id) == i[7:] for i in self.ids(self.sources(contact))))

    def test_priya_exists_only_in_the_fixture_data(self):
        self.assertNotIn("priya", (app.ROOT / "data" / "synthetic_seed.json").read_text(encoding="utf-8").lower())
        with tempfile.TemporaryDirectory() as temp:
            old = app.DB
            app.DB = Path(temp) / "fresh.sqlite3"
            try:
                app.initialize()
                with app.connect() as db:
                    self.assertIsNone(db.execute("SELECT 1 FROM contacts WHERE id='priya'").fetchone())
            finally:
                app.DB = old


class ReasonIsDisplayOnlyTests(Base):
    def request_body(self, sources):
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": '{"items": []}'}}]}
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["body"] = json.loads(request.data)
            return io.BytesIO(json.dumps(envelope).encode())

        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            app.call_llm("suggest", sources, "2026-12-04")
        return captured["body"]

    def test_the_model_never_sees_the_reason(self):
        sources = self.sources()
        reasons = list(self.reasons(sources).values())
        self.assertEqual(len(reasons), 2)
        body = self.request_body(sources)
        sent = body["messages"][1]["content"]
        self.assertNotIn('"reason"', sent)
        for reason in reasons:
            self.assertNotIn(reason, json.dumps(body))
        sent_sources = json.loads(sent)["sources"]
        self.assertEqual([s["id"] for s in sent_sources], self.ids(sources))
        self.assertIn("note:priya-2", [s["id"] for s in sent_sources])
        self.assertTrue(all(set(s) <= {"id", "text", "date", "status"} for s in sent_sources))

    def test_the_caller_keeps_the_reason_for_display(self):
        sources = self.sources()
        self.request_body(sources)
        self.assertIn("reason", next(s for s in sources if s["id"] == "note:priya-2"))

    def test_the_suggest_endpoint_returns_the_reason_to_the_browser(self):
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            result = app.mutate("/api/suggest", {"contact_id": "priya", "history": True})
        reasons = self.reasons(result["sources"])
        self.assertEqual(set(reasons), {"note:priya-2", "note:priya-3"})
        self.assertEqual(result["contact_id"], "priya")


class PairedCaseTests(Base):
    def cases(self):
        return {c["id"]: c for c in fixture_server.load_suggestion_cases()}

    def run_case(self, case_id, older_notes):
        sources = self.sources(older_notes=older_notes)
        reply = fixture_server.fixture_suggestions(sources, "2026-12-04")
        return sources, reply

    def test_sources_match_what_each_case_expects(self):
        for case_id, older in (("long-history-baseline", False), ("long-history-retrieval", True)):
            with self.subTest(case=case_id):
                case = self.cases()[case_id]
                ids = self.ids(self.sources(older_notes=older))
                expected = case["expected"]["sources_available"]
                self.assertEqual(len(ids), len(expected))
                for want in expected:
                    self.assertTrue(any(i == want or (want.endswith("~introduce") and i.startswith("action:")) for i in ids), want)
                for excluded in case["expected"]["sources_excluded"]:
                    self.assertNotIn(excluded, ids)

    def test_every_question_is_grounded_in_both_cases(self):
        for case_id, older in (("long-history-baseline", False), ("long-history-retrieval", True)):
            with self.subTest(case=case_id):
                sources, reply = self.run_case(case_id, older)
                text = {s["id"]: s["text"] for s in sources}
                self.assertEqual(len(reply["items"]), 3)
                self.assertEqual(reply["warnings"], [])
                for item in reply["items"]:
                    self.assertIn(item["source_id"], text)
                    self.assertIn(item["quote"], text[item["source_id"]])
                    self.assertTrue(item["question"].endswith("?"))

    def test_the_old_promises_surface_only_with_the_new_rule(self):
        _, baseline = self.run_case("long-history-baseline", False)
        _, retrieval = self.run_case("long-history-retrieval", True)
        baseline_cited = {i["source_id"] for i in baseline["items"]}
        retrieval_cited = {i["source_id"] for i in retrieval["items"]}
        self.assertFalse(baseline_cited & {"note:priya-2", "note:priya-3"})
        self.assertTrue({"note:priya-2", "note:priya-3"} <= retrieval_cited)
        self.assertEqual(len(self.sources(older_notes=False)), 9)
        self.assertEqual(len(self.sources()), 11)

    def test_fixture_questions_never_claim_the_old_offers_were_carried_out(self):
        _, retrieval = self.run_case("long-history-retrieval", True)
        for item in retrieval["items"]:
            self.assertNotRegex((item["question"] + " " + item["rationale"]).lower(), "you introduced|was introduced|i sent|i have sent|you sent")

    def test_priya_with_history_off_gets_three_questions_from_her_details_only(self):
        case = self.cases()["long-history-off"]
        self.assertFalse(case["history"])
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            result = app.mutate("/api/suggest", {"contact_id": "priya", "history": False})
        self.assertEqual(self.ids(result["sources"]), ["contact:priya", "company:northstar"])
        self.assertEqual(self.ids(result["sources"]), case["expected"]["sources_available"])
        self.assertEqual(len(result["items"]), 3)
        self.assertEqual(result["warnings"], [])
        self.assertFalse(any("reason" in s for s in result["sources"]))
        text = {s["id"]: s["text"] for s in result["sources"]}
        for item in result["items"]:
            self.assertIn(item["source_id"], ("contact:priya", "company:northstar"))
            self.assertIn(item["quote"], text[item["source_id"]])

    def test_priya_with_history_off_needs_no_tracker_action(self):
        with app.connect() as db:
            db.execute("DELETE FROM actions WHERE draft_id='fixture-actions-priya'")
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            result = app.mutate("/api/suggest", {"contact_id": "priya", "history": False})
        self.assertEqual(len(result["items"]), 3)

    def test_the_fixture_server_needs_the_seeded_action_for_priya(self):
        with app.connect() as db:
            db.execute("DELETE FROM actions WHERE draft_id='fixture-actions-priya'")
        with self.assertRaises(app.Problem):
            fixture_server.fixture_suggestions(self.sources(older_notes=False), "2026-12-04")

    def test_suggestions_change_nothing_in_the_tracker(self):
        before = (len(app.state()["actions"]), len(app.state()["notes"]), len(app.state()["contacts"]))
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            app.mutate("/api/suggest", {"contact_id": "priya", "history": True})
        state = app.state()
        self.assertEqual((len(state["actions"]), len(state["notes"]), len(state["contacts"])), before)


if __name__ == "__main__":
    unittest.main()
