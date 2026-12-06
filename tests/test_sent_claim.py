"""Issue #6 part B (review request): a suggestion that says something was sent, shared or received is flagged when its source does not.

The flag is deterministic and offline, in the style of the past-hire flag: the item is kept, marked for review with a warning, and never
dropped or retried. The model replies here are hand-written FIXTURES (data/suggestion_cases.json, case 'with-actions-sent-claim'), not a
live model; a live re-run of the original 5-of-5 observation is pending. See docs/evaluation.md.
"""
import contextlib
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

WARNING = "Check this question: it says something was sent, shared or received that its source does not state. "
OUTLINE_Q = "Would you still be open to reviewing the one-page pilot evaluation outline I sent?"
OUTLINE_QUOTE = "She offered to review a one-page pilot evaluation outline."
PHRASES = ["I sent", "you sent", "we sent", "I've sent", "I have sent", "you've sent", "you have sent", "I already sent", "I just sent",
           "I shared", "you shared", "we shared", "I have shared", "I received", "you received", "you've received", "you have received",
           "we already received"]


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()
        with app.connect() as db:
            fixture_server.seed_actions(db)

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def sources(self, history=True):
        with app.connect() as db:
            return app.contact_context(db, "maya", history)

    def outline_action(self, sources):
        return next(s for s in sources if s["id"].startswith("action:") and "review my one-page pilot evaluation outline" in s["text"])

    def item(self, question, source_id="contact:maya", quote="Product strategy lead", rationale="Context."):
        return {"question": question, "rationale": rationale, "source_id": source_id, "quote": quote}

    def flagged(self, question, rationale="Context.", sources=None, source_id="contact:maya", quote="Product strategy lead"):
        items = app.validate_output("suggest", {"items": [self.item(question, source_id, quote, rationale)]}, sources or self.sources(False), "2026-12-06")
        self.assertEqual(len(items), 1, "the item is never dropped")
        return bool(app.item_warnings(items))


class ExactCaseTests(Base):
    def test_the_outline_i_sent_question_is_warned_not_rejected(self):
        sources = self.sources()
        action = self.outline_action(sources)
        self.assertIn("Wait for Maya to review my one-page pilot evaluation outline", action["text"])
        self.assertNotIn(" sent", action["text"].replace("Send", ""))
        items = app.validate_output("suggest", {"items": [self.item(OUTLINE_Q, action["id"], OUTLINE_QUOTE, "A waiting thread records the offer.")]}, sources, "2026-12-06")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["question"], OUTLINE_Q)
        self.assertEqual(app.item_warnings(items), [WARNING + OUTLINE_Q])
        self.assertNotIn("_sent_claim", items[0])

    def test_the_same_wording_is_not_warned_when_the_cited_source_says_it(self):
        sources = [{"id": "note:x", "text": "I sent Maya the one-page pilot evaluation outline yesterday."}]
        item = self.item(OUTLINE_Q, "note:x", "I sent Maya the one-page pilot evaluation outline", "The note says it was sent.")
        items = app.validate_output("suggest", {"items": [item]}, sources, "2026-12-06")
        self.assertEqual(app.item_warnings(items), [])

    def test_a_source_that_says_it_with_different_words_still_counts(self):
        for says in ("You sent me the draft.", "We shared the plan last week.", "Maya received the outline."):
            with self.subTest(source=says):
                sources = [{"id": "note:x", "text": says + " Then we talked."}]
                items = app.validate_output("suggest", {"items": [self.item("What did you think of the outline I sent?", "note:x", "Then we talked.")]}, sources, "2026-12-06")
                self.assertEqual(app.item_warnings(items) == [], bool(app.SENT_CLAIM.search(says)))


class PhraseTests(Base):
    def test_each_listed_phrase_is_flagged_in_the_question(self):
        for phrase in PHRASES:
            with self.subTest(phrase=phrase):
                self.assertTrue(self.flagged(f"How did the outline {phrase} land with your team?"))

    def test_each_listed_phrase_is_flagged_in_the_rationale(self):
        for phrase in PHRASES:
            with self.subTest(phrase=phrase):
                self.assertTrue(self.flagged("What does your team need next?", rationale=f"Follows up on what {phrase}."))

    def test_case_differences_are_flagged(self):
        for text in ("the outline i SENT", "the outline You Received", "I SHARED it", "the outline I'VE SENT", "i Have Sent it", "the outline I’ve shared"):
            with self.subTest(text=text):
                self.assertTrue(self.flagged(f"Any thoughts on {text}?"))

    def test_extra_spaces_and_lines_between_the_words_are_flagged(self):
        self.assertTrue(self.flagged("Any thoughts on the outline I   sent?"))
        self.assertTrue(self.flagged("Any thoughts on the outline you\nreceived?"))

    def test_no_false_warning_on_unrelated_wording(self):
        for text in ("Would you like me to send the outline?", "Could I share the outline with you?", "What is a shared interest in evaluation?",
                     "How is the received wisdom on pilots changing?", "Did she send the outline?", "What is the sentence structure?",
                     "Shall I send the example after our call?", "How do you share results with leadership?", "What did you receive from the pilot?",
                     "Would you like to review the outline I agreed to send?", "How do teams resent delays?", "Anything you would like to share?"):
            with self.subTest(text=text):
                self.assertFalse(self.flagged(text))

    def test_whole_words_only(self):
        for text in ("the outline I sentenced", "the outline I sentient", "the outline you receivedly", "the outline we shared-memory"):
            with self.subTest(text=text):
                matched = bool(app.SENT_CLAIM.search(text))
                self.assertEqual(self.flagged(f"Any thoughts on {text}?"), matched)
        self.assertFalse(app.SENT_CLAIM.search("I sentenced"))
        self.assertFalse(app.SENT_CLAIM.search("you receivedly"))

    def test_the_two_flags_can_both_apply_and_both_warn(self):
        items = app.validate_output("suggest", {"items": [self.item("How did the outline I sent help the analysts you hired?")]}, self.sources(False), "2026-12-06")
        warnings = app.item_warnings(items)
        self.assertEqual(len(warnings), 2)
        self.assertTrue(warnings[0].startswith("Check this question: it mentions a past hire"))
        self.assertTrue(warnings[1].startswith(WARNING))


class NeverDroppedOrRetriedTests(Base):
    def test_a_flagged_reply_keeps_all_its_questions_and_is_not_retried(self):
        replies = [self.item(OUTLINE_Q), self.item("What is the team working on?"), self.item("What does a week look like?")]
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"items": replies})}}]}
        calls = []

        def fake_urlopen(request, timeout=None):
            calls.append(request)
            return io.BytesIO(json.dumps(envelope).encode())

        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            result = app.call_llm("suggest", self.sources(False), "2026-12-06")
        self.assertEqual((len(calls), result["attempts"], len(result["items"])), (1, 1, 3))
        self.assertEqual(result["warnings"], [WARNING + OUTLINE_Q])

    def test_the_prompt_rule_is_unchanged(self):
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": '{"items": []}'}}]}
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["system"] = json.loads(request.data)["messages"][0]["content"]
            return io.BytesIO(json.dumps(envelope).encode())

        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            app.call_llm("suggest", self.sources(), "2026-12-06")
        self.assertIn("Never state or imply that anything was sent, received, agreed, answered or finished unless the quoted text says so", captured["system"])

    def test_extraction_is_not_affected(self):
        sources = [{"id": "input", "text": "I sent the outline to Maya. I will send the example by Friday."}]
        item = {"text": "Send the example", "due_date": None, "uncertainty": "", "category": "next_action", "target_name": "Maya", "actor": "user",
                "time_window": "", "source_id": "input", "quote": "I will send the example by Friday."}
        items = app.validate_output("extract", {"items": [item], "complete": True, "warnings": []}, sources, "2026-12-06")
        self.assertEqual(app.item_warnings(items), [])


class FixtureFlagTests(Base):
    def suggest(self, history=True, claim=True):
        with patch.object(fixture_server, "SENT_CLAIM_REPLY", claim), patch.object(app, "call_llm", fixture_server.fixture_llm):
            return app.mutate("/api/suggest", {"contact_id": "maya", "history": history})

    def test_the_fixture_reply_shows_the_warning_and_keeps_three_questions(self):
        result = self.suggest()
        self.assertEqual(len(result["items"]), 3)
        self.assertEqual(result["warnings"], [WARNING + OUTLINE_Q])
        self.assertIn(OUTLINE_Q, [i["question"] for i in result["items"]])
        text = {s["id"]: s["text"] for s in result["sources"]}
        for item in result["items"]:
            self.assertIn(item["quote"], text[item["source_id"]])

    def test_history_off_gives_the_normal_reply_and_no_warning(self):
        result = self.suggest(history=False)
        self.assertEqual(result["warnings"], [])
        self.assertEqual([s["id"] for s in result["sources"]], ["contact:maya", "company:northstar"])
        self.assertEqual(len(result["items"]), 3)

    def test_a_history_off_question_with_the_wording_is_warned(self):
        self.assertTrue(self.flagged("How did the example I shared help your team?"))

    def test_without_the_flag_the_existing_reply_is_unchanged_and_has_no_warning(self):
        result = self.suggest(claim=False)
        expected = next(c for c in fixture_server.load_suggestion_cases() if c["id"] == "with-actions")["fixture_response"]["items"]
        self.assertEqual([i["question"] for i in result["items"]], [i["question"] for i in expected])
        self.assertEqual(result["warnings"], [])

    def test_no_existing_fixture_reply_is_flagged(self):
        for case in fixture_server.load_suggestion_cases():
            if case["id"] == "with-actions-sent-claim":
                continue
            for item in case["fixture_response"]["items"]:
                with self.subTest(case=case["id"], question=item["question"]):
                    self.assertIsNone(app.SENT_CLAIM.search(item["question"] + " " + item["rationale"]))

    def test_the_flag_needs_with_actions_and_defaults_off(self):
        parser = fixture_server.make_parser()
        self.assertFalse(parser.parse_args([]).with_sent_claim)
        self.assertTrue(parser.parse_args(["--with-actions", "--with-sent-claim"]).with_sent_claim)
        with patch.object(sys, "argv", ["fixture_server.py", "--with-sent-claim"]), contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            fixture_server.main()
        self.assertIn("--with-sent-claim needs --with-actions", err.getvalue())

    def test_suggestions_create_no_tracker_actions_notes_or_contacts(self):
        before = (len(app.state()["actions"]), len(app.state()["notes"]), len(app.state()["contacts"]))
        self.suggest()
        self.suggest(history=False)
        state = app.state()
        self.assertEqual((len(state["actions"]), len(state["notes"]), len(state["contacts"])), before)


if __name__ == "__main__":
    unittest.main()
