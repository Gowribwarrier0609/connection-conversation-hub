"""Issue #29: a timing phrase is checked against the whole note, not only the quoted sentence.
Application-validation fixtures with hand-written replies; not live AI."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app

N09 = ("Jordan Lee said recruiting for the analyst roles opens up properly in January or February with the "
       "in-time cycle. I told her I'd reach out again then.")
REMOVED = "Timing phrase was not found"


def validate(note, quote, phrase, extra_sources=()):
    item = {"text": "Reach out to Jordan again", "category": "next_action", "target_name": "Jordan", "due_date": None,
            "source_id": "input", "quote": quote, "uncertainty": "", "actor": "user", "time_window": phrase}
    sources = [{"id": "input", "text": note}, *extra_sources]
    return app.validate_output("extract", {"items": [item], "complete": True, "warnings": []}, sources, "2026-11-02")[0]


class TimingPhraseTests(unittest.TestCase):
    def test_phrase_in_a_different_sentence_than_the_quote_is_kept(self):
        row = validate(N09, "I told her I'd reach out again then.", "in January or February")
        self.assertEqual(row["time_window"], "in January or February")
        self.assertNotIn(REMOVED, row["uncertainty"])

    def test_case_and_extra_whitespace_are_ignored(self):
        row = validate("I will send it sometime next month.", "I will send it sometime next month.", "Next   Month")
        self.assertEqual(row["time_window"], "Next   Month")

    def test_phrase_in_the_quote_is_still_kept(self):
        row = validate("I will send it this week.", "I will send it this week.", "this week")
        self.assertEqual(row["time_window"], "this week")

    def test_phrase_absent_from_the_note_is_removed_with_the_existing_note(self):
        row = validate("I will send the outline sometime soon.", "I will send the outline sometime soon.", "next week")
        self.assertEqual(row["time_window"], "")
        self.assertIn(REMOVED, row["uncertainty"])
        self.assertIn("removed; check the note", row["uncertainty"])

    def test_phrase_only_in_non_note_context_is_removed(self):
        context = {"id": "source_contact", "text": "Source contact: Maya; company id northstar. Application closes next week."}
        row = validate("I will send the outline sometime soon.", "I will send the outline sometime soon.", "next week", [context])
        self.assertEqual(row["time_window"], "")
        self.assertIn(REMOVED, row["uncertainty"])

    def test_whole_words_only(self):
        for phrase, note in (("soon", "I will send it sooner than planned."), ("Friday", "I send it on Fridays.")):
            row = validate(note, note, phrase)
            self.assertEqual(row["time_window"], "", phrase)
            self.assertIn(REMOVED, row["uncertainty"])

    def test_known_limitation_phrase_in_copied_text_inside_the_note_is_kept(self):
        # The app cannot tell pasted text from the user's own words, so this is accepted; the user still reviews it.
        note = "I agreed to send nothing. Copied text: send everything by Friday. We set no day."
        row = validate(note, "I agreed to send nothing.", "by Friday")
        self.assertEqual(row["time_window"], "by Friday")

    def test_phrase_helper(self):
        self.assertTrue(app.phrase_in_text("by the end of the month", "I will send it BY  the end of the month."))
        self.assertFalse(app.phrase_in_text("", "anything"))
        self.assertFalse(app.phrase_in_text("a.b", "axb"))  # regex characters are escaped


if __name__ == "__main__":
    unittest.main()
