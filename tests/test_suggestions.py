"""Issue #6 (part A) checks on conversation suggestions and the context they use.

These use hand-written FIXTURE replies (data/suggestion_cases.json), not a live model. They check that the
retrieval, validation and display pipeline keeps suggestions grounded: exact quotes, only this contact's
context, at most three questions, and a flag when a rationale claims a past hire its source does not state.
They say nothing about how well a real model writes suggestions; see docs/evaluation.md.
"""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
import fixture_server


class SuggestionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()
        # The 'with-actions' and Priya cases need seeded data and are covered by tests/test_suggestion_actions.py and tests/test_older_notes.py.
        self.cases = {c["id"]: c for c in fixture_server.load_suggestion_cases() if c["contact_id"] == "maya" and not c["id"].startswith("with-actions") and not c.get("purpose")}

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def sources(self, contact="maya", history=True):
        with app.connect() as db:
            return app.contact_context(db, contact, history)

    def suggest(self, history=True, contact="maya"):
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            return app.mutate("/api/suggest", {"contact_id": contact, "history": history})

    def question(self, text, rationale, source_id="contact:maya", quote="Product strategy lead"):
        return {"question": text, "rationale": rationale, "source_id": source_id, "quote": quote}

    def check(self, items, sources=None):
        return app.validate_output("suggest", {"items": items}, sources or self.sources(history=False), "2026-12-01")

    # Paired cases: the same contact with and without history.

    def test_paired_cases_use_the_expected_context(self):
        for case_id, case in self.cases.items():
            with self.subTest(case=case_id):
                ids = [s["id"] for s in self.sources(history=case["history"])]
                self.assertEqual(ids, case["expected"]["sources_available"])
                for excluded in case["expected"]["sources_excluded"]:
                    self.assertNotIn(excluded, ids)

    def test_no_history_case_uses_only_contact_and_company_details(self):
        result = self.suggest(history=False)
        self.assertEqual([s["id"] for s in result["sources"]], ["contact:maya", "company:northstar"])
        self.assertTrue(result["items"])
        self.assertTrue(all(i["source_id"] in ("contact:maya", "company:northstar") for i in result["items"]))

    def test_history_case_can_follow_up_on_the_recent_note(self):
        result = self.suggest(history=True)
        cited = {i["source_id"] for i in result["items"]}
        self.assertIn("note:maya-2", cited)
        self.assertTrue(cited <= {s["id"] for s in result["sources"]})

    def test_other_contacts_notes_are_never_in_the_context(self):
        for history in (True, False):
            ids = [s["id"] for s in self.sources("maya", history)]
            self.assertFalse(any(i in ids for i in ("note:eli-1", "note:samira-1")))
        eli = [s["id"] for s in self.sources("eli", True)]
        self.assertIn("note:eli-1", eli)
        self.assertNotIn("note:maya-2", eli)

    # Grounding of every displayed question.

    def test_every_fixture_quote_is_an_exact_excerpt_of_its_source(self):
        for case_id, case in self.cases.items():
            sources = {s["id"]: s["text"] for s in self.sources(history=case["history"])}
            for item in case["fixture_response"]["items"]:
                with self.subTest(case=case_id, question=item["question"]):
                    self.assertIn(item["quote"], sources[item["source_id"]])
                    self.assertTrue(item["question"].endswith("?"))
                    self.assertTrue(item["rationale"].strip())

    def test_fixture_replies_have_at_most_three_questions_and_no_past_hire_claims(self):
        for case in self.cases.values():
            items = case["fixture_response"]["items"]
            self.assertLessEqual(len(items), app.MAX_SUGGESTIONS)
            result = self.suggest(history=case["history"])
            self.assertEqual(result["warnings"], [])
            for item in items:
                self.assertIsNone(app.PAST_HIRE_CLAIM.search(item["question"] + " " + item["rationale"]))

    def test_hiring_preference_stays_a_preference(self):
        item = self.cases["without-history"]["fixture_response"]["items"][2]
        self.assertIn("hiring people who turn interviews into measurable outcomes", item["quote"])
        self.assertIn("stated interest", item["rationale"])
        self.assertNotRegex(item["question"].lower(), "you hired|successful")

    def test_unsupported_past_hire_claim_is_flagged_not_hidden(self):
        bad = self.question("How did you decide which analysts to bring on?", "Maya has successfully hired people who turn interviews into outcomes.",
                            quote="hiring people who turn interviews into measurable outcomes")
        items = self.check([bad], self.sources(history=False))
        self.assertEqual(len(items), 1)
        warnings = app.item_warnings(items)
        self.assertEqual(len(warnings), 1)
        self.assertIn("past hire", warnings[0])
        self.assertNotIn("_past_hire_claim", items[0])

    def test_past_hire_wording_is_not_flagged_when_the_source_states_it(self):
        sources = [{"id": "note:x", "text": "Maya said her team hired two analysts last spring."}]
        item = self.question("How did the two analysts you hired settle in?", "The note says her team hired two analysts.", "note:x", "her team hired two analysts")
        items = app.validate_output("suggest", {"items": [item]}, sources, "2026-12-01")
        self.assertEqual(app.item_warnings(items), [])

    def test_quote_must_be_in_the_cited_source_not_another(self):
        wrong = self.question("What is the team working on?", "Context.", "company:northstar", "Product strategy lead")
        with self.assertRaises(app.Problem):
            self.check([wrong])

    def test_four_or_five_valid_suggestions_return_the_first_three(self):
        for count in (4, 5):
            items = [self.question(f"Question {i}?", "Reason.") for i in range(count)]
            kept = self.check(items)
            self.assertEqual([k["question"] for k in kept], ["Question 0?", "Question 1?", "Question 2?"], count)

    def test_suggestions_beyond_the_third_are_dropped_without_being_examined(self):
        items = [self.question(f"Question {i}?", "Reason.") for i in range(3)]
        items.append(self.question("Fourth?", "Reason.", source_id="note:missing", quote="not in any source"))
        items.append({"question": "Not even an object"})
        self.assertEqual(len(self.check(items)), 3)

    def test_a_problem_inside_the_first_three_is_still_rejected(self):
        items = [self.question("One?", "Reason."), self.question("Two?", "Reason.", quote="not in the source"), self.question("Three?", "Reason.")]
        with self.assertRaises(app.Problem):
            self.check(items)

    def test_runaway_output_is_still_rejected(self):
        self.assertEqual(app.MAX_SUGGESTION_REPLY, 5)
        items = [self.question(f"Question {i}?", "Reason.") for i in range(app.MAX_SUGGESTION_REPLY + 1)]
        with self.assertRaises(app.Problem):
            self.check(items)
        self.assertEqual(len(self.check(items[:app.MAX_SUGGESTION_REPLY])), app.MAX_SUGGESTIONS)

    def test_an_overshooting_reply_is_not_retried_and_the_user_gets_three_questions(self):
        import io
        import json
        replies = [self.question(f"Question {i}?", "Reason.") for i in range(5)]
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"items": replies})}}]}
        calls = []

        def fake_urlopen(request, timeout=None):
            calls.append(request)
            return io.BytesIO(json.dumps(envelope).encode())

        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            result = app.call_llm("suggest", self.sources(history=False), "2026-12-01")
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["attempts"], 1)
        self.assertEqual(len(result["items"]), 3)
        self.assertEqual(result["warnings"], [])

    def test_prompt_states_the_preference_rule_and_the_cap(self):
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": '{"items": []}'}}]}
        captured = {}

        def fake_urlopen(request, timeout=None):
            import io
            import json
            captured["system"] = json.loads(request.data)["messages"][0]["content"]
            return io.BytesIO(json.dumps(envelope).encode())

        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            app.call_llm("suggest", self.sources(history=False), "2026-12-01")
        self.assertIn("at most three questions", captured["system"])
        self.assertIn("never present it as a past hire", captured["system"])

    def test_suggestions_change_nothing_in_the_tracker(self):
        before = (len(app.state()["actions"]), len(app.state()["contacts"]), len(app.state()["notes"]))
        self.suggest(history=True)
        self.suggest(history=False)
        state = app.state()
        self.assertEqual((len(state["actions"]), len(state["contacts"]), len(state["notes"])), before)

    def test_fixture_server_only_serves_maya(self):
        with self.assertRaises(app.Problem):
            self.suggest(contact="eli")


if __name__ == "__main__":
    unittest.main()
