"""Issue #50: the completed-items filter must not silently drop a promise the model labelled as completed.

Synthetic notes and a patched model reply; nothing here says how a live model behaves. The replay of saved live
responses is replay_filter.py (see docs/evaluation.md).
"""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


def completed(quote, text="Done item"):
    return {"text": text, "category": "completed_context", "target_name": "Maya", "due_date": None,
            "source_id": "input", "quote": quote, "uncertainty": "", "actor": "other", "time_window": ""}


class FutureWordingFilterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def extract(self, text, items):
        result = {"items": items, "complete": True, "warnings": []}
        checked = lambda kind, sources, date: {**result, "items": app.validate_output(kind, result, sources, date)}
        with patch.object(app, "call_llm", checked):
            return app.mutate("/api/extract", {"contact_id": "maya", "date": "2026-11-02", "text": text})

    def test_each_future_wording_is_kept_for_review(self):
        quotes = ["Eli said he'd introduce me to his manager.", "She said she'd send the deck.",
                  "Maya intends to forward my resume.", "Maya hopes to introduce us next month.",
                  "Maya is gonna share the notes.", "Maya expects to hear back from finance.",
                  "Maya wants to review the outline.", "Maya could introduce me to her lead.",
                  "Maya should send the slides.", "Eli will send the slots."]
        for quote in quotes:
            with self.subTest(quote=quote):
                out = self.extract(quote, [completed(quote)])
                self.assertEqual(len(out["draft"]["review"]), 1)
                row = out["draft"]["review"][0]
                self.assertEqual((row["status"], row["selected"]), ("waiting", False))
                self.assertIn("future or conditional promise", row["uncertainty"])
                self.assertEqual(out["filtered_completed"], 0)

    def test_curly_and_straight_apostrophes_are_treated_alike(self):
        # Notes pasted from email or documents use U+2019; the filter must not drop these (reported on PR #51).
        for mark in ("'", "\u2019", "\u02bc"):
            for quote in [f"Eli said he{mark}d introduce me to his manager.", f"Maya said she{mark}ll send the deck.",
                          f"Maya won{mark}t reply.", f"I{mark}d reach out to Maya again next week."]:
                with self.subTest(quote=quote):
                    self.assertTrue(app.FUTURE_PROMISE.search(quote))
                    out = self.extract(quote, [completed(quote)])
                    self.assertEqual(len(out["draft"]["review"]), 1)
                    row = out["draft"]["review"][0]
                    self.assertEqual((row["status"], row["selected"]), ("waiting", False))
                    self.assertIn("future or conditional promise", row["uncertainty"])
                    self.assertEqual(out["filtered_completed"], 0)

    def test_contracted_past_regret_is_not_kept(self):
        for mark in ("'", "\u2019"):
            for quote in [f"I probably should{mark}ve emailed Maya sooner.", f"She could{mark}ve replied earlier."]:
                with self.subTest(quote=quote):
                    out = self.extract(quote, [completed(quote)])
                    self.assertEqual(out["draft"]["review"], [])
                    self.assertEqual(out["filtered_completed"], 1)

    def test_curly_apostrophe_does_not_keep_plain_completed_items(self):
        quote = "Maya\u2019s team answered my question."
        out = self.extract(quote, [completed(quote)])
        self.assertEqual(out["draft"]["review"], [])
        self.assertEqual(out["filtered_completed"], 1)

    def test_past_regret_with_should_have_is_not_kept(self):
        for quote in ["I probably should have emailed Maya sooner.", "She could have replied earlier."]:
            with self.subTest(quote=quote):
                out = self.extract(quote, [completed(quote)])
                self.assertEqual(out["draft"]["review"], [])
                self.assertEqual(out["filtered_completed"], 1)

    def test_plain_completed_items_are_still_removed_and_counted(self):
        text = "I thanked Maya. Maya answered my question about the AI team. Maya sent the deck yesterday."
        items = [completed("I thanked Maya."), completed("Maya answered my question about the AI team."),
                 completed("Maya sent the deck yesterday.")]
        out = self.extract(text, items)
        self.assertEqual(out["draft"]["review"], [])
        self.assertEqual(out["filtered_completed"], 3)
        self.assertEqual(out["draft"]["result"]["filtered_completed"], 3)

    def test_count_covers_only_removed_items(self):
        text = "I thanked Maya. Eli said he'd introduce me to his manager."
        out = self.extract(text, [completed("I thanked Maya."), completed("Eli said he'd introduce me to his manager.")])
        self.assertEqual(len(out["draft"]["review"]), 1)
        self.assertEqual(out["filtered_completed"], 1)

    def test_manual_draft_has_no_filtered_count(self):
        out = app.mutate("/api/manual-draft", {"contact_id": "maya", "date": "2026-11-02", "text": "Manual action entry (user created)."})
        self.assertNotIn("filtered_completed", out)


if __name__ == "__main__":
    unittest.main()
