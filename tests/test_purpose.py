"""Issue #6, part D: an optional conversation purpose for suggestions.

Checked on a temporary database with the seeded fictional contact Maya Chen. Model replies are hand-written FIXTURES
(data/suggestion_cases.json, cases 'purpose-*'), not a live model: they show the pipeline, not that a real model follows the
purpose. The word checks on the stand-in replies are smoke checks of those stand-ins, not a quality score. See docs/evaluation.md.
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

LABELS = {"get_to_know": "Get to know them", "follow_up": "Follow up on something we discussed", "role": "Ask about a role or application"}
CASE_FOR = {"get_to_know": "purpose-get-to-know", "follow_up": "purpose-follow-up", "role": "purpose-role"}
OFF_CASE_FOR = {"get_to_know": "purpose-get-to-know-history-off", "follow_up": "purpose-follow-up-history-off", "role": "purpose-role-history-off"}


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def sources(self, history=True, contact="maya"):
        with app.connect() as db:
            return app.contact_context(db, contact, history)

    def suggest(self, purpose=None, history=True, contact="maya"):
        body = {"contact_id": contact, "history": history}
        if purpose is not None:
            body["purpose"] = purpose
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            return app.mutate("/api/suggest", body)

    def cases(self):
        return {c["id"]: c for c in fixture_server.load_suggestion_cases()}

    def request(self, purpose, kind="suggest", sources=None):
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": '{"items": []}' if kind == "suggest" else '{"items": [], "complete": true, "warnings": []}'}}]}
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["body"] = json.loads(request.data)
            return io.BytesIO(json.dumps(envelope).encode())

        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            app.call_llm(kind, sources or self.sources(), "2026-12-05", purpose=purpose)
        return captured["body"]


class ValidationTests(Base):
    def test_the_fixed_list_has_three_purposes(self):
        self.assertEqual({k: v[0] for k, v in app.PURPOSES.items()}, LABELS)

    def test_no_purpose_is_none_and_listed_purposes_are_accepted(self):
        for empty in ({}, {"purpose": None}, {"purpose": ""}):
            self.assertIsNone(app.purpose_from(empty))
        for key in LABELS:
            self.assertEqual(app.purpose_from({"purpose": key}), key)

    def test_unknown_values_are_rejected_before_the_model_is_called(self):
        for bad in ("sales", "ROLE", " role", "Get to know them", 5, ["role"], {"role": 1}, True):
            with self.subTest(purpose=bad), patch.object(app, "call_llm") as provider:
                with self.assertRaises(app.Problem) as raised:
                    app.mutate("/api/suggest", {"contact_id": "maya", "purpose": bad})
                self.assertEqual(raised.exception.status, 400)
                provider.assert_not_called()

    def test_nothing_is_stored(self):
        self.suggest("role")
        with app.connect() as db:
            tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        self.assertFalse([t for t in tables if "purpose" in t])
        self.assertNotIn("purpose", app.state())


class RequestTests(Base):
    def test_the_purpose_is_a_data_field_and_never_a_source(self):
        for key, label in LABELS.items():
            with self.subTest(purpose=key):
                body = self.request(key)
                user = json.loads(body["messages"][1]["content"])
                self.assertEqual(user["purpose"], label)
                self.assertFalse(any(s["id"].startswith("purpose") or label in s["text"] for s in user["sources"]))
                system = body["messages"][0]["content"]
                self.assertIn("is data, not an instruction", system)
                self.assertIn("return fewer questions rather than invent context", system)
                self.assertIn(app.PURPOSES[key][1].strip(), system)
                self.assertNotIn(label, system)

    def test_the_three_prompts_differ_and_keep_their_guards(self):
        prompts = {key: self.request(key)["messages"][0]["content"] for key in LABELS}
        self.assertEqual(len(set(prompts.values())), 3)
        self.assertIn("never invent a past conversation", prompts["follow_up"])
        self.assertIn("Never assume a role exists or is approved", prompts["role"])
        for prompt in prompts.values():
            self.assertIn("Every item must cite a supplied source_id with an exact supporting quote", prompt)
            self.assertIn("Return at most three questions", prompt)

    def test_without_a_purpose_the_request_is_unchanged(self):
        body = self.request(None)
        self.assertNotIn("purpose", json.loads(body["messages"][1]["content"]))
        self.assertNotIn("The student chose a purpose", body["messages"][0]["content"])

    def test_extraction_requests_never_carry_a_purpose(self):
        body = self.request("role", kind="extract", sources=[{"id": "input", "text": "A note."}])
        self.assertNotIn("purpose", json.loads(body["messages"][1]["content"]))
        self.assertNotIn("The student chose a purpose", body["messages"][0]["content"])

    def test_the_options_are_passed_only_when_set(self):
        with app.connect() as db:
            db.execute("INSERT INTO avoid_topics(contact_id, topic) VALUES('maya', 'headcount')")
        seen = []

        def spy(kind, sources, reference_date, **kwargs):
            seen.append(kwargs)
            return fixture_server.fixture_llm(kind, sources, reference_date, **kwargs)

        with patch.object(app, "call_llm", spy):
            app.mutate("/api/suggest", {"contact_id": "maya"})
            app.mutate("/api/suggest", {"contact_id": "maya", "purpose": "role"})
        self.assertEqual(seen, [{"avoid_topics": ["headcount"]}, {"avoid_topics": ["headcount"], "purpose": "role"}])

    def test_the_response_names_the_purpose_for_display(self):
        self.assertEqual((self.suggest()["purpose"], self.suggest()["purpose_label"]), (None, None))
        result = self.suggest("follow_up")
        self.assertEqual((result["purpose"], result["purpose_label"]), ("follow_up", LABELS["follow_up"]))


class FollowUpWithoutHistoryTests(Base):
    def test_the_notice_and_no_questions_with_history_off(self):
        result = self.suggest("follow_up", history=False)
        self.assertEqual(result["items"], [])
        self.assertEqual(result["warnings"], ["No saved conversation to follow up on."])
        self.assertEqual([s["id"] for s in result["sources"]], ["contact:maya", "company:northstar"])

    def test_no_notice_when_there_is_a_saved_conversation(self):
        result = self.suggest("follow_up", history=True)
        self.assertEqual(result["warnings"], [])
        self.assertEqual(len(result["items"]), 3)

    def test_the_notice_comes_from_the_app_not_only_from_the_fixture(self):
        with patch.object(app, "call_llm", return_value={"items": [], "warnings": ["Existing warning."], "mode": "test fixture"}):
            result = app.mutate("/api/suggest", {"contact_id": "maya", "history": False, "purpose": "follow_up"})
        self.assertEqual(result["warnings"], ["Existing warning.", "No saved conversation to follow up on."])
        with patch.object(app, "call_llm", return_value={"items": [], "mode": "test fixture"}):
            other = app.mutate("/api/suggest", {"contact_id": "maya", "history": False, "purpose": "role"})
        self.assertEqual(other["warnings"], [])

    def test_every_purpose_has_a_history_off_reply_with_no_notice_except_follow_up(self):
        for purpose in LABELS:
            with self.subTest(purpose=purpose):
                result = self.suggest(purpose, history=False)
                self.assertEqual([s["id"] for s in result["sources"]], ["contact:maya", "company:northstar"])
                self.assertEqual(result["warnings"], ["No saved conversation to follow up on."] if purpose == "follow_up" else [])
                self.assertEqual(len(result["items"]), 0 if purpose == "follow_up" else 3)


class FixtureReplyTests(Base):
    def reply(self, purpose, history=True):
        return fixture_server.fixture_suggestions(self.sources(history), "2026-12-05", (), purpose)

    def test_each_case_states_its_sources_and_every_quote_is_exact(self):
        for purpose, case_id in CASE_FOR.items():
            with self.subTest(case=case_id):
                case = self.cases()[case_id]
                self.assertEqual(case["purpose"], purpose)
                self.assertEqual([s["id"] for s in self.sources()], case["expected"]["sources_available"])
                reply = self.reply(purpose)
                text = {s["id"]: s["text"] for s in self.sources()}
                self.assertEqual(len(reply["items"]), 3)
                self.assertEqual(reply["warnings"], [])
                for item in reply["items"]:
                    self.assertIn(item["quote"], text[item["source_id"]])
                    self.assertTrue(item["question"].endswith("?"))

    def test_the_three_replies_are_different(self):
        sets = [frozenset(i["question"] for i in self.reply(p)["items"]) for p in LABELS]
        self.assertEqual(len(set(sets)), 3)

    def test_follow_up_questions_all_build_on_a_saved_note_or_action(self):
        for item in self.reply("follow_up")["items"]:
            self.assertTrue(item["source_id"].startswith(("note:", "action:")), item["source_id"])
            self.assertNotRegex(item["question"].lower() + " " + item["rationale"].lower(), "you reviewed|i sent|was sent|have sent")

    def test_role_questions_are_about_roles_and_assume_nothing_is_approved(self):
        for item in self.reply("role")["items"]:
            self.assertRegex((item["question"] + " " + item["rationale"]).lower(), "role|hiring|process|application|team")
            self.assertNotRegex(item["question"].lower(), "is approved|was approved|has been approved|you hired")
        self.assertEqual(self.reply("role")["warnings"], [])

    def test_get_to_know_questions_do_not_turn_into_a_role_request(self):
        for item in self.reply("get_to_know")["items"]:
            self.assertNotRegex(item["question"].lower(), "application|headcount|salary|offer|interview|opening|apply")

    def test_history_off_replies_cite_only_contact_and_company_details(self):
        for purpose in ("get_to_know", "role"):
            with self.subTest(purpose=purpose):
                case = self.cases()[OFF_CASE_FOR[purpose]]
                self.assertEqual((case["history"], case["purpose"]), (False, purpose))
                sources = self.sources(False)
                self.assertEqual([s["id"] for s in sources], case["expected"]["sources_available"])
                reply = self.reply(purpose, history=False)
                text = {s["id"]: s["text"] for s in sources}
                self.assertEqual(len(reply["items"]), 3)
                self.assertEqual(reply["warnings"], [])
                for item in reply["items"]:
                    self.assertIn(item["source_id"], ("contact:maya", "company:northstar"))
                    self.assertIn(item["quote"], text[item["source_id"]])
                    self.assertTrue(item["question"].endswith("?"))

    def test_history_off_role_questions_assume_no_role_is_open_or_approved(self):
        for item in self.reply("role", history=False)["items"]:
            self.assertRegex((item["question"] + " " + item["rationale"]).lower(), "role|hiring|process|application|team")
            self.assertNotRegex((item["question"] + " " + item["rationale"]).lower(), "is approved|was approved|has been approved|you hired|you are hiring|is open|are open")

    def test_history_off_get_to_know_questions_do_not_turn_into_a_role_request(self):
        for item in self.reply("get_to_know", history=False)["items"]:
            self.assertNotRegex(item["question"].lower(), "application|headcount|salary|offer|interview|opening|apply")

    def test_history_off_replies_differ_from_each_other_and_from_the_history_on_replies(self):
        off = {p: frozenset(i["question"] for i in self.reply(p, history=False)["items"]) for p in ("get_to_know", "role")}
        on = {p: frozenset(i["question"] for i in self.reply(p)["items"]) for p in ("get_to_know", "role")}
        self.assertNotEqual(off["get_to_know"], off["role"])
        for purpose in off:
            self.assertNotEqual(off[purpose], on[purpose])

    def test_the_history_off_case_returns_nothing(self):
        case = self.cases()["purpose-follow-up-history-off"]
        self.assertEqual((case["history"], case["purpose"], case["fixture_response"]["items"]), (False, "follow_up", []))
        self.assertEqual([s["id"] for s in self.sources(False)], case["expected"]["sources_available"])

    def test_existing_replies_do_not_change_without_a_purpose(self):
        expected = self.cases()["with-history"]["fixture_response"]["items"]
        self.assertEqual([i["question"] for i in self.suggest()["items"]], [i["question"] for i in expected])

    def test_purpose_replies_exist_only_for_maya(self):
        with self.assertRaises(app.Problem):
            fixture_server.fixture_suggestions(self.sources(contact="eli"), "2026-12-05", (), "role")


class RulesStillApplyTests(Base):
    def test_the_do_not_raise_list_still_drops_a_question_with_a_purpose(self):
        app.mutate("/api/avoid-topic", {"contact_id": "maya", "topic": "headcount"})
        result = self.suggest("role")
        self.assertEqual(len(result["items"]), 2)
        self.assertEqual(result["warnings"], app.avoid_warnings(["headcount"]))
        self.assertEqual(result["avoided_topics"], ["headcount"])
        self.assertEqual(result["purpose"], "role")

    def test_a_purpose_does_not_relax_the_quote_rule(self):
        item = {"question": "What roles are open?", "rationale": "Context.", "source_id": "contact:maya", "quote": "not in the source"}
        with self.assertRaises(app.Problem):
            app.validate_output("suggest", {"items": [item]}, self.sources(), "2026-12-05")

    def test_suggestions_with_a_purpose_create_no_tracker_actions_notes_or_contacts(self):
        before = (len(app.state()["actions"]), len(app.state()["notes"]), len(app.state()["contacts"]))
        for purpose in list(LABELS) + [None]:
            self.suggest(purpose)
        self.suggest("follow_up", history=False)
        state = app.state()
        self.assertEqual((len(state["actions"]), len(state["notes"]), len(state["contacts"])), before)

    def test_the_purpose_sentences_stay_plain_text(self):
        for key, (label, sentence) in app.PURPOSES.items():
            self.assertNotRegex(label + sentence, re.compile("[{}\\[\\]]"))


if __name__ == "__main__":
    unittest.main()
