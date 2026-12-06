"""Issue #6, part E: variety of question kinds.

Checked on a temporary database with the fictional contacts Jordan Lee and Sam Ortiz (tests/fixture_server.py, --with-variety).
Model replies are hand-written FIXTURES (data/suggestion_cases.json, cases 'variety-*'), not a live model: they show the labels are
validated, shown and counted, not that a real model varies its questions. The source-spread numbers are a test metric on the
stand-ins only; the app never warns about them. See docs/evaluation.md.
"""
import copy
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

TODAY = dt.date(2026, 12, 6)
KINDS = ["follow_up", "clarify", "perspective", "next_step"]


def spread(items):
    """Test metric: (distinct kinds, distinct cited sources, distinct cited source types)."""
    return (len({i.get("kind") for i in items if i.get("kind")}), len({i["source_id"] for i in items}),
            len({i["source_id"].split(":")[0] for i in items}))


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()
        with app.connect() as db:
            fixture_server.seed_variety(db, TODAY)

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def sources(self, contact="jordan", history=True):
        with app.connect() as db:
            return app.contact_context(db, contact, history)

    def suggest(self, contact="jordan", history=True, purpose=None):
        body = {"contact_id": contact, "history": history}
        if purpose:
            body["purpose"] = purpose
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            return app.mutate("/api/suggest", body)

    def cases(self):
        return {c["id"]: c for c in fixture_server.load_suggestion_cases()}

    def item(self, kind="perspective", question="What first drew you to process mapping?"):
        item = {"question": question, "rationale": "Context.", "source_id": "contact:jordan", "quote": "Interested in process mapping"}
        if kind is not None:
            item["kind"] = kind
        return item

    def check(self, items, sources=None):
        return app.validate_output("suggest", {"items": items}, sources or self.sources(history=False), "2026-12-06")


class SchemaAndValidationTests(Base):
    def test_the_live_schema_requires_one_of_four_kinds_for_suggestions_only(self):
        item = app.schema_for("suggest")["properties"]["items"]["items"]
        self.assertEqual(item["properties"]["kind"], {"type": "string", "enum": KINDS})
        self.assertIn("kind", item["required"])
        self.assertEqual(list(app.QUESTION_KINDS), KINDS)
        self.assertNotIn("kind", app.schema_for("extract")["properties"]["items"]["items"]["properties"])

    def test_each_known_kind_is_accepted(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                self.assertEqual(self.check([self.item(kind)])[0]["kind"], kind)

    def test_an_unknown_kind_is_rejected(self):
        for bad in ("other", "", "Follow up", "FOLLOW_UP", 5, None, ["follow_up"]):
            with self.subTest(kind=bad), self.assertRaises(app.Problem):
                item = self.item(None)
                item["kind"] = bad
                self.check([item])

    def test_a_missing_kind_is_tolerated_and_never_guessed(self):
        item = self.item(None, "Would you still like me to send the one-page example I promised?")
        kept = self.check([item])
        self.assertEqual(len(kept), 1)
        self.assertNotIn("kind", kept[0])

    def test_the_other_required_fields_are_still_required(self):
        for missing in ("question", "rationale", "source_id", "quote"):
            with self.subTest(missing=missing), self.assertRaises(app.Problem):
                item = self.item("perspective")
                del item[missing]
                self.check([item])

    def test_the_quote_rule_still_applies_with_a_kind(self):
        item = self.item("clarify")
        item["quote"] = "not in the source"
        with self.assertRaises(app.Problem):
            self.check([item])


class PromptTests(Base):
    def request(self, purpose=None, kind="suggest", topics=()):
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": '{"items": []}' if kind == "suggest" else '{"items": [], "complete": true, "warnings": []}'}}]}
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["body"] = json.loads(request.data)
            return io.BytesIO(json.dumps(envelope).encode())

        sources = self.sources() if kind == "suggest" else [{"id": "input", "text": "A note."}]
        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            app.call_llm(kind, sources, "2026-12-06", topics, purpose)
        return captured["body"]

    def test_the_prompt_asks_for_a_mix_without_inventing_and_keeps_every_guard(self):
        for purpose in (None, "role"):
            with self.subTest(purpose=purpose):
                system = self.request(purpose, topics=["a topic"])["messages"][0]["content"]
                for phrase in ("follow_up (builds on", "clarify (asks about", "perspective (an open question", "next_step (asks about",
                               "Prefer a mix of kinds rather than three of the same kind", "do not draw all three questions from one source",
                               "never invent context to add variety", "return fewer questions if the sources support only one kind",
                               "Every item must cite a supplied source_id with an exact supporting quote", "Return at most five questions: the app keeps the first three that do not use a marked topic",  # topics are passed here, so the five-question wording (part C review)
                               "never present it as a past hire", "DO NOT RAISE"):
                    self.assertIn(phrase, system)

    def test_extraction_prompts_never_mention_kinds(self):
        self.assertNotIn("Give each question a kind", self.request(kind="extract")["messages"][0]["content"])

    def test_kinds_are_not_sent_as_sources(self):
        user = json.loads(self.request()["messages"][1]["content"])
        self.assertFalse(any("kind" in s for s in user["sources"]))


class SameKindNoteTests(Base):
    def items(self, kinds):
        return [self.item(k) for k in kinds]

    def test_three_of_one_kind_get_a_soft_note_naming_it(self):
        for kind, label in (("follow_up", "follow up"), ("clarify", "clarify"), ("perspective", "their view"), ("next_step", "next step")):
            with self.subTest(kind=kind):
                self.assertEqual(app.variety_warnings(self.items([kind] * 3)),
                                 [f"All three questions are the same kind ({label}). Check whether another angle is worth asking."])

    def test_no_note_for_a_mix_for_fewer_than_three_or_for_missing_kinds(self):
        self.assertEqual(app.variety_warnings(self.items(["follow_up", "clarify", "follow_up"])), [])
        self.assertEqual(app.variety_warnings(self.items(["perspective", "perspective"])), [])
        self.assertEqual(app.variety_warnings(self.items(["perspective"])), [])
        self.assertEqual(app.variety_warnings([]), [])
        self.assertEqual(app.variety_warnings(self.items(["follow_up", "follow_up", None])), [])
        self.assertEqual(app.variety_warnings(self.items([None, None, None])), [])

    def test_no_note_whenever_a_purpose_is_chosen(self):
        for purpose in app.PURPOSES:
            self.assertEqual(app.variety_warnings(self.items(["follow_up"] * 3), purpose), [])

    def test_a_reply_of_one_kind_is_not_dropped_or_retried(self):
        replies = [self.item("follow_up", f"Question {n}?") for n in range(3)]
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"items": replies})}}]}
        calls = []

        def fake_urlopen(request, timeout=None):
            calls.append(request)
            return io.BytesIO(json.dumps(envelope).encode())

        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            result = app.call_llm("suggest", self.sources(history=False), "2026-12-06")
            with_purpose = app.call_llm("suggest", self.sources(history=False), "2026-12-06", (), "get_to_know")
        self.assertEqual((len(calls), result["attempts"], len(result["items"])), (2, 1, 3))
        self.assertEqual(result["warnings"], app.variety_warnings(replies))
        self.assertEqual(with_purpose["warnings"], [])

    def test_a_do_not_raise_drop_that_leaves_two_questions_gives_no_note(self):
        app.mutate("/api/avoid-topic", {"contact_id": "sam", "topic": "decision-log template"})
        result = self.suggest("sam")
        self.assertEqual(len(result["items"]), 2)
        self.assertEqual(result["warnings"], app.avoid_warnings(["decision-log template"]))


class FixtureCaseTests(Base):
    def test_the_mixed_reply_has_three_kinds_from_three_sources(self):
        result = self.suggest("jordan")
        self.assertEqual(spread(result["items"]), (3, 3, 2))
        self.assertEqual([i["kind"] for i in result["items"]], self.cases()["variety-mixed"]["expected"]["kinds"])
        self.assertEqual(result["warnings"], [])
        self.assertEqual(len(result["items"]), 3)

    def test_the_same_kind_reply_shows_the_note_and_keeps_all_three_questions(self):
        result = self.suggest("sam")
        self.assertEqual(spread(result["items"])[0], 1)
        self.assertEqual(len(result["items"]), 3)
        self.assertEqual(result["warnings"], ["All three questions are the same kind (follow up). Check whether another angle is worth asking."])

    def test_history_off_replies_are_details_only_with_two_questions_and_no_note(self):
        for contact, case_id in (("jordan", "variety-sparse"), ("sam", "variety-same-kind-history-off")):
            with self.subTest(contact=contact):
                result = self.suggest(contact, history=False)
                case = self.cases()[case_id]
                self.assertEqual([s["id"] for s in result["sources"]], case["expected"]["sources_available"])
                self.assertEqual(len(result["items"]), 2)
                self.assertEqual(spread(result["items"])[0], 1)
                self.assertEqual(result["warnings"], [])
                self.assertTrue(all(i["source_id"] in ("contact:" + contact, "company:northstar") for i in result["items"]))

    def test_every_variety_case_states_what_it_expects_and_quotes_exactly(self):
        for case_id in ("variety-mixed", "variety-same-kind", "variety-sparse", "variety-same-kind-history-off"):
            with self.subTest(case=case_id):
                case = self.cases()[case_id]
                sources = self.sources(case["contact_id"], case["history"])
                self.assertEqual([s["id"] for s in sources], case["expected"]["sources_available"])
                text = {s["id"]: s["text"] for s in sources}
                items = case["fixture_response"]["items"]
                self.assertEqual([i["kind"] for i in items], case["expected"]["kinds"])
                for item in items:
                    self.assertIn(item["quote"], text[item["source_id"]])
                    self.assertTrue(item["question"].endswith("?"))
                self.assertEqual(bool(app.variety_warnings(items)), case["expected"]["same_kind_note"])
                for excluded in case["expected"]["sources_excluded"] if "sources_excluded" in case["expected"] else []:
                    self.assertNotIn(excluded, [s["id"] for s in sources])

    def test_the_fixture_questions_do_not_claim_anything_was_sent_or_happened(self):
        for case_id in ("variety-mixed", "variety-same-kind"):
            for item in self.cases()[case_id]["fixture_response"]["items"]:
                self.assertNotRegex((item["question"] + " " + item["rationale"]).lower(), "i sent|was sent|you sent|have sent|was introduced|you introduced")

    def test_colleagues_notes_never_reach_these_contacts(self):
        for contact in ("jordan", "sam"):
            ids = [s["id"] for s in self.sources(contact)]
            self.assertFalse(any(i.startswith(("note:maya", "note:eli")) for i in ids))
        self.assertFalse(any(s["id"].startswith("note:sam") for s in self.sources("jordan")))
        self.assertFalse(any(s["id"].startswith("note:jordan") for s in self.sources("sam")))

    def test_purpose_replies_exist_only_for_maya_so_these_contacts_reject_a_purpose(self):
        with self.assertRaises(app.Problem):
            self.suggest("jordan", purpose="role")

    def test_suggestions_create_no_tracker_actions_notes_or_contacts(self):
        before = (len(app.state()["actions"]), len(app.state()["notes"]), len(app.state()["contacts"]))
        for contact in ("jordan", "sam"):
            self.suggest(contact)
            self.suggest(contact, history=False)
        state = app.state()
        self.assertEqual((len(state["actions"]), len(state["notes"]), len(state["contacts"])), before)

    def test_kinds_are_not_stored_anywhere(self):
        self.suggest("jordan")
        with app.connect() as db:
            tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            columns = [c[1] for t in tables for c in db.execute(f"PRAGMA table_info({t})")]
        self.assertNotIn("kind", columns)


class ExistingRepliesUnchangedTests(Base):
    EXISTING = ("with-history", "without-history", "with-actions", "long-history-baseline", "long-history-retrieval", "long-history-off",
                "avoid-complying", "avoid-ignoring", "avoid-details-only", "purpose-get-to-know", "purpose-follow-up", "purpose-role",
                "purpose-follow-up-history-off", "purpose-get-to-know-history-off", "purpose-role-history-off")

    def test_no_existing_reply_carries_a_kind_so_none_can_show_a_note(self):
        for case_id in self.EXISTING:
            with self.subTest(case=case_id):
                items = self.cases()[case_id]["fixture_response"]["items"]
                self.assertFalse(any("kind" in i for i in items))
                self.assertEqual(app.variety_warnings(items), [])

    def test_mayas_default_reply_is_the_same_as_before(self):
        result = self.suggest("maya")
        expected = self.cases()["with-history"]["fixture_response"]["items"]
        self.assertEqual([i["question"] for i in result["items"]], [i["question"] for i in expected])
        self.assertEqual(result["warnings"], [])
        self.assertFalse(any("kind" in i for i in result["items"]))

    def test_baseline_repetition_in_the_existing_stand_ins_is_recorded(self):
        """Observation for docs/evaluation.md: (distinct cited sources, distinct source types) per existing reply, no kinds."""
        got = {c: spread(self.cases()[c]["fixture_response"]["items"])[1:] for c in self.EXISTING}
        self.assertEqual(got["with-history"], (1, 1))
        self.assertEqual(got["without-history"], (2, 2))
        self.assertEqual(got["purpose-get-to-know"], (1, 1))
        self.assertEqual(got["purpose-follow-up"], (2, 1))
        self.assertEqual(got["avoid-complying"], (2, 1))
        self.assertEqual(got["purpose-role"], (3, 3))


class FlagTests(unittest.TestCase):
    def test_the_contacts_exist_only_with_the_flag(self):
        self.assertTrue(fixture_server.make_parser().parse_args(["--with-variety"]).with_variety)
        self.assertFalse(fixture_server.make_parser().parse_args([]).with_variety)
        self.assertNotIn("jordan", (app.ROOT / "data" / "synthetic_seed.json").read_text(encoding="utf-8").lower())
        with tempfile.TemporaryDirectory() as temp:
            old = app.DB
            app.DB = Path(temp) / "fresh.sqlite3"
            try:
                app.initialize()
                with app.connect() as db:
                    self.assertIsNone(db.execute("SELECT 1 FROM contacts WHERE id IN ('jordan','sam')").fetchone())
            finally:
                app.DB = old


if __name__ == "__main__":
    unittest.main()
