"""Issue #54: which timing phrases get a date suggestion (#20 rules, code only; the model is not involved).

Three tiers: deterministic arithmetic and period ends get a suggestion with the rule shown; ranges get a documented point
("by" and "within" phrases are deadlines, so the end of the range); genuinely vague phrases get none. Dates are checked
against the calendar: 2026-11-02 is a Monday, 2026-11-05 a Thursday, 2026-11-07 a Saturday.
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import due_suggestions
from due_suggestions import RULES, suggest_due_date

MON, THU, SAT = "2026-11-02", "2026-11-05", "2026-11-07"

# phrase -> {note date: expected date}
TABLE = {
    # one day, with or without a time of day
    "tomorrow": {MON: "2026-11-03", SAT: "2026-11-08"},
    "tomorrow morning": {MON: "2026-11-03"},
    "by tomorrow afternoon": {MON: "2026-11-03"},
    "first thing tomorrow": {MON: "2026-11-03"},
    "tomorrow at 3pm": {MON: "2026-11-03"},
    "tomorrow at 3:30 pm": {MON: "2026-11-03"},
    "the day after tomorrow": {MON: "2026-11-04", SAT: "2026-11-09"},
    "today": {MON: "2026-11-02"},
    "tonight": {MON: "2026-11-02"},
    "by end of day": {MON: "2026-11-02"},
    # arithmetic from an anchor
    "exactly one week from today": {MON: "2026-11-09", THU: "2026-11-12"},
    "a week from today": {MON: "2026-11-09"},
    "two weeks from now": {MON: "2026-11-16"},
    "10 days from today": {MON: "2026-11-12"},
    "a week from tomorrow": {MON: "2026-11-10"},
    "a week from Friday": {MON: "2026-11-13", THU: "2026-11-13"},
    "two weeks from Monday": {MON: "2026-11-23"},
    "a month from today": {MON: "2026-12-02"},
    "in two weeks": {MON: "2026-11-16"},
    "in a couple of days": {MON: "2026-11-04"},
    # ranges: "within" is a deadline
    "within two weeks": {MON: "2026-11-16"},
    "within a week": {MON: "2026-11-09"},
    "within 10 days": {MON: "2026-11-12"},
    "within the next 3 days": {MON: "2026-11-05"},
    "in the next two weeks": {MON: "2026-11-16"},
    "in under a month": {MON: "2026-12-02"},
    # weeks
    "next week": {MON: "2026-11-09", THU: "2026-11-12"},
    "sometime next week": {MON: "2026-11-09"},
    "by next week": {MON: "2026-11-09"},
    "later this week": {MON: "2026-11-06", THU: "2026-11-06", SAT: "2026-11-13"},
    "end of next week": {MON: "2026-11-13", THU: "2026-11-13", SAT: "2026-11-13"},
    "the week after next": {MON: "2026-11-16", THU: "2026-11-19"},
    "early next week": {MON: "2026-11-09", THU: "2026-11-09", SAT: "2026-11-09"},
    "start of next week": {MON: "2026-11-09"},
    # weekdays and period ends (existing #20 rules)
    "this coming Friday": {MON: "2026-11-06"},
    "coming Friday": {MON: "2026-11-06"},
    "Friday afternoon": {MON: "2026-11-06"},
    "by Friday": {MON: "2026-11-06"},
    "next Friday": {MON: "2026-11-13"},
    "by the end of the month": {MON: "2026-11-30"},
    "the end of next month": {MON: "2026-12-31"},
    "next month": {MON: "2026-12-02"},
    "before Christmas": {MON: "2026-12-23"},
    "before New Year": {MON: "2026-12-30"},
}

VAGUE = ["soon", "sometime", "at some point", "whenever", "in the spring", "in the new year", "a few months", "in a few days",
         "in a few weeks", "a few weeks from now", "after the holidays", "mid-December", "December or January", "next quarter",
         "over the weekend", "this weekend", "when recruiting starts", "before the deadline", "a week from", "a week from the interview",
         "two weeks from whenever", "within 0 days", "in 0 days", "within the week", "any day now", "ASAP", ""]


class CoverageTable(unittest.TestCase):
    def test_every_listed_phrase_gets_the_documented_date(self):
        for phrase, by_note in TABLE.items():
            for note, expected in by_note.items():
                with self.subTest(phrase=phrase, note=note):
                    found = suggest_due_date(phrase, note)
                    self.assertIsNotNone(found, phrase)
                    self.assertEqual(found["date"], expected)

    def test_vague_phrases_stay_without_a_suggestion(self):
        for phrase in VAGUE:
            for note in (MON, THU, SAT):
                with self.subTest(phrase=phrase, note=note):
                    self.assertIsNone(suggest_due_date(phrase, note))

    def test_every_rule_can_be_reached(self):
        # A rule nothing can trigger is a bug: "the day after tomorrow" used to be unreachable.
        reached = {suggest_due_date(phrase, note)["rule"] for phrase, by_note in TABLE.items() for note in by_note}
        self.assertEqual(set(RULES) - reached, set())

    def test_every_suggestion_explains_itself(self):
        for phrase, by_note in TABLE.items():
            note = next(iter(by_note))
            found = suggest_due_date(phrase, note)
            self.assertIn(note, found["explanation"], phrase)
            self.assertTrue(found["explanation"].startswith(RULES[found["rule"]]), phrase)

    def test_a_time_of_day_never_changes_the_date(self):
        for suffix in ("", " morning", " afternoon", " evening", " night", " at noon", " at 9am", " at 9:30 pm", " first thing", " EOD"):
            self.assertEqual(suggest_due_date("tomorrow" + suffix, MON)["date"], "2026-11-03", suffix)
            self.assertEqual(suggest_due_date("next Friday" + suffix, MON)["date"], "2026-11-13", suffix)

    def test_phrases_are_not_matched_inside_longer_text(self):
        for phrase in ("tomorrow or the day after", "a week from today if the budget is approved", "within two weeks of the offer",
                       "tomorrow, maybe next week", "end of next week or the week after"):
            self.assertIsNone(suggest_due_date(phrase, MON), phrase)

    def test_a_suggestion_never_goes_before_the_note_date(self):
        for phrase, by_note in TABLE.items():
            for note, expected in by_note.items():
                self.assertGreaterEqual(expected, note, phrase)


if __name__ == "__main__":
    unittest.main()
