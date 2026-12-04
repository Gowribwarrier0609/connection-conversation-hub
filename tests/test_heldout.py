"""Issue #3 checks on held-out synthetic notes.

These use hand-written FIXTURE responses (tests/fixture_server.py), not a live model. They show the
validation, review, approval and storage pipeline keeps actor, status, conditions, timing and evidence.
They say nothing about how well a real model extracts proposals; see docs/evaluation.md.
"""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
import fixture_server


class HeldOutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()
        self.cases = {c["id"]: c for c in fixture_server.load_cases()}

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def extract(self, case_id):
        case = self.cases[case_id]
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            return case, app.mutate("/api/extract", {"contact_id": "maya", "date": case["date"], "text": case["text"]})["draft"]

    def counts(self):
        with app.connect() as db:
            return {t: db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("actions", "contacts", "notes")}

    def approve(self, draft, rows=None):
        return app.mutate("/api/approve", {"draft_id": draft["id"], "items": rows if rows is not None else draft["review"]})

    def test_expected_versus_observed_for_every_case(self):
        for case_id, case in self.cases.items():
            with self.subTest(case=case_id):
                _, draft = self.extract(case_id)
                proposals = draft["result"]["items"]
                self.assertEqual(len(proposals), len(case["expected"]))
                for want, got, row in zip(case["expected"], proposals, draft["review"]):
                    self.assertEqual(got["category"], want["category"])
                    self.assertEqual(got["actor"], want["actor"])
                    self.assertEqual(row["actor"], want["actor"])
                    self.assertEqual(row["status"], want["status"])
                    self.assertEqual(row["due_date"], want["due_date"])
                    self.assertEqual(row["time_window"], want["time_window"])
                    if want["condition"]:
                        self.assertIn(want["condition"], row["uncertainty"])

    def test_evidence_is_an_exact_excerpt_of_the_source_note(self):
        for case_id, case in self.cases.items():
            _, draft = self.extract(case_id)
            for item in draft["result"]["items"]:
                self.assertIn(item["quote"], case["text"], case_id)
                self.assertEqual(item["source_id"], "input")

    def test_conditional_third_party_promise_keeps_condition_and_is_not_done(self):
        _, draft = self.extract("three-statuses")
        promise = draft["review"][2]
        self.assertEqual((promise["actor"], promise["status"]), ("other", "waiting"))
        self.assertIn("manager approves the budget", promise["uncertainty"])
        self.approve(draft)
        saved = {a["text"]: a for a in app.state()["actions"]}["Await Maya's introduction to the hiring lead"]
        self.assertEqual(saved["status"], "waiting")
        self.assertEqual(saved["actor"], "other")
        self.assertIn("manager approves the budget", saved["uncertainty"])
        self.assertIn("if her manager approves the budget", saved["evidence"])

    def test_next_month_keeps_window_and_leaves_due_date_blank(self):
        _, draft = self.extract("next-month-window")
        self.approve(draft)
        saved = app.state()["actions"][0]
        self.assertIsNone(saved["due_date"])
        self.assertEqual(saved["time_window"], "next month")

    def test_ambiguous_wish_to_reconnect_is_proposed_with_uncertainty_and_no_date(self):
        _, draft = self.extract("ambiguous-reconnect")
        self.assertEqual(len(draft["review"]), 1)
        row = draft["review"][0]
        self.assertEqual((row["due_date"], row["time_window"], row["status"]), (None, "at some point", "open"))
        self.assertIn("Nothing was agreed", row["uncertainty"])

    def test_extraction_alone_creates_no_actions_or_contacts_and_target_stays_unlinked(self):
        before = self.counts()
        _, draft = self.extract("unconfirmed-target")
        self.assertEqual(self.counts(), before)
        self.assertEqual(app.state()["actions"], [])
        self.assertIsNone(draft["review"][0]["target_contact_id"])
        self.assertFalse(draft["review"][0]["create_contact"])
        self.approve(draft)
        saved = app.state()["actions"][0]
        self.assertIsNone(saved["target_contact_id"])
        self.assertEqual(saved["target_name"], "")
        self.assertEqual(self.counts()["contacts"], before["contacts"])

    def test_reviewer_edits_to_new_fields_are_saved(self):
        _, draft = self.extract("next-month-window")
        row = dict(draft["review"][0], actor="unclear", time_window="late in the month", uncertainty="Reviewer: confirm with Maya.")
        self.approve(draft, [row])
        saved = app.state()["actions"][0]
        self.assertEqual((saved["actor"], saved["time_window"], saved["uncertainty"]), ("unclear", "late in the month", "Reviewer: confirm with Maya."))

    def test_invalid_actor_or_oversized_fields_are_rejected_on_approval(self):
        _, draft = self.extract("next-month-window")
        for change in ({"actor": "robot"}, {"time_window": "x" * 201}, {"uncertainty": 5}):
            with self.assertRaises(app.Problem):
                self.approve(draft, [dict(draft["review"][0], **change)])
        self.assertEqual(app.state()["actions"], [])

    def test_future_promise_marked_completed_is_flagged_and_not_defaulted_to_done(self):
        text = "Maya said she will forward my resume to Eli after she receives it. I thanked Maya."
        future = {"text": "Maya forwarded my resume", "category": "completed_context", "target_name": "Maya", "due_date": None,
                  "source_id": "input", "quote": "Maya said she will forward my resume to Eli after she receives it.",
                  "uncertainty": "", "actor": "other", "time_window": ""}
        plain = {**future, "text": "Thanked Maya", "quote": "I thanked Maya.", "actor": "user"}
        # Plain completed items on either side must be removed without shifting
        # the retained promise's evidence to a different proposal on approval.
        result = {"items": [plain.copy(), future, plain.copy()], "complete": True, "warnings": []}
        checked = lambda kind, sources, date: {**result, "items": app.validate_output(kind, result, sources, date)}
        with patch.object(app, "call_llm", checked):
            draft = app.mutate("/api/extract", {"contact_id": "maya", "date": "2026-11-02", "text": text})["draft"]
        self.assertEqual(len(draft["result"]["items"]), 1)
        self.assertEqual(len(draft["review"]), 1)
        self.assertTrue(draft["result"]["items"][0]["_future_promise"])
        row = draft["review"][0]
        self.assertEqual(row["index"], 0)
        self.assertEqual(row["status"], "waiting")
        self.assertFalse(row["selected"])
        self.assertIn("future or conditional promise", row["uncertainty"])
        self.assertEqual(app.state()["actions"], [])
        row["selected"] = True
        self.approve(draft, [row])
        saved = app.state()["actions"][0]
        self.assertEqual(saved["status"], "waiting")
        self.assertEqual(saved["evidence"], future["quote"])

    def test_validation_retains_completed_category_for_legacy_compatibility(self):
        text = "Maya answered that product strategy and research work on AI."
        item = {"text": "Maya answered", "category": "completed_context", "target_name": "Maya", "due_date": None,
                "source_id": "input", "quote": text, "uncertainty": "", "actor": "other", "time_window": ""}
        result = app.validate_output("extract", {"items": [item], "complete": True, "warnings": []}, [{"id": "input", "text": text}], "2026-11-02")
        self.assertNotIn("_future_promise", result[0])

    def test_timing_phrase_not_in_evidence_is_removed_with_a_note(self):
        text = "I will send the outline sometime soon."
        item = {"text": "Send outline", "category": "next_action", "target_name": "", "due_date": None, "source_id": "input",
                "quote": text, "uncertainty": "", "actor": "user", "time_window": "next month"}
        result = app.validate_output("extract", {"items": [item], "complete": True, "warnings": []}, [{"id": "input", "text": text}], "2026-11-02")
        self.assertEqual(result[0]["time_window"], "")
        self.assertIn("Timing phrase was not found", result[0]["uncertainty"])

    def test_invented_date_on_vague_commitment_is_still_cleared(self):
        text = "I will reconnect with Maya sometime next month."
        item = {"text": "Reconnect with Maya", "category": "next_action", "target_name": "Maya", "due_date": "2026-12-01", "source_id": "input",
                "quote": text, "uncertainty": "", "actor": "user", "time_window": "next month"}
        result = app.validate_output("extract", {"items": [item], "complete": True, "warnings": []}, [{"id": "input", "text": text}], "2026-11-02")
        self.assertIsNone(result[0]["due_date"])
        self.assertEqual(result[0]["time_window"], "next month")

    def test_unknown_actor_from_model_is_rejected_and_old_style_items_still_accepted(self):
        text = "I will send Maya the outline."
        base = {"text": "Send outline", "category": "next_action", "target_name": "Maya", "due_date": None, "source_id": "input",
                "quote": text, "uncertainty": ""}
        sources = [{"id": "input", "text": text}]
        with self.assertRaises(app.Problem):
            app.validate_output("extract", {"items": [dict(base, actor="robot", time_window="")], "complete": True, "warnings": []}, sources, "2026-11-02")
        old = app.validate_output("extract", {"items": [dict(base)], "complete": True, "warnings": []}, sources, "2026-11-02")
        self.assertEqual(app.review_extras(old[0]), {"actor": "unclear", "time_window": "", "uncertainty": ""})

    def test_schema_requires_the_new_fields_for_strict_structured_output(self):
        item = app.schema_for("extract")["properties"]["items"]["items"]
        self.assertIn("actor", item["required"])
        self.assertIn("time_window", item["required"])
        self.assertEqual(item["properties"]["actor"]["enum"], ["user", "other", "unclear"])
        self.assertNotIn("actor", app.schema_for("suggest")["properties"]["items"]["items"]["properties"])

    def test_review_saved_before_the_new_fields_still_gets_them(self):
        _, draft = self.extract("next-month-window")
        old_style = [{k: v for k, v in draft["review"][0].items() if k not in ("actor", "time_window", "uncertainty")}]
        app.mutate("/api/draft/save", {"draft_id": draft["id"], "items": old_style})
        restored = app.state()["pending_drafts"][0]["review"][0]
        self.assertEqual((restored["actor"], restored["time_window"]), ("user", "next month"))

    def test_new_columns_exist_after_initialize(self):
        with closing(sqlite3.connect(app.DB)) as db:
            columns = {r[1] for r in db.execute("PRAGMA table_info(actions)")}
        self.assertTrue({"actor", "time_window", "uncertainty"} <= columns)


if __name__ == "__main__":
    unittest.main()
