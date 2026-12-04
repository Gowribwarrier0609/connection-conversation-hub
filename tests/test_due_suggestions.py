"""Issue #20: rule-based due date suggestions. Dates below are checked against the calendar, not the AI."""
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
from due_suggestions import suggest_due_date


def date_for(phrase, note_date):
    found = suggest_due_date(phrase, note_date)
    return found["date"] if found else None


class RuleTests(unittest.TestCase):
    # 2026-12-02 is a Wednesday.
    def test_offsets_and_relative_periods(self):
        cases = {"next week": "2026-12-09", "in two weeks": "2026-12-16", "in 2 weeks": "2026-12-16",
                 "in a week": "2026-12-09", "in a couple of weeks": "2026-12-16", "in three days": "2026-12-05",
                 "next month": "2027-01-02", "in a month": "2027-01-02", "in 2 months": "2027-02-02",
                 "tomorrow": "2026-12-03", "day after tomorrow": "2026-12-04"}
        for phrase, expected in cases.items():
            self.assertEqual(date_for(phrase, "2026-12-02"), expected, phrase)

    def test_period_ends_and_this_week(self):
        for phrase, expected in {"by the end of the month": "2026-12-31", "end of this month": "2026-12-31",
                                 "end of next month": "2027-01-31", "this week": "2026-12-04",
                                 "by the end of the week": "2026-12-04"}.items():
            self.assertEqual(date_for(phrase, "2026-12-02"), expected, phrase)
        self.assertEqual(date_for("this week", "2026-12-05"), "2026-12-11")  # Saturday: the coming Friday

    def test_weekdays(self):
        for phrase, expected in {"by Friday": "2026-12-04", "Monday": "2026-12-07", "on Monday": "2026-12-07",
                                 "next Friday": "2026-12-11", "next Wednesday": "2026-12-09",
                                 "this Thursday": "2026-12-03"}.items():
            self.assertEqual(date_for(phrase, "2026-12-02"), expected, phrase)
        self.assertEqual(date_for("by Wednesday", "2026-12-02"), "2026-12-09")  # same weekday means a week later
        self.assertEqual(date_for("next Monday", "2026-12-05"), "2026-12-07")  # Saturday note: Monday is next week

    def test_holidays(self):
        self.assertEqual(date_for("before the Christmas holidays", "2026-12-02"), "2026-12-23")
        self.assertEqual(date_for("before Christmas", "2026-11-02"), "2026-12-23")
        self.assertEqual(date_for("before New Year", "2026-12-02"), "2026-12-30")
        self.assertEqual(date_for("before Christmas", "2026-12-28"), "2027-12-23")  # already passed this year

    def test_month_end_and_year_end_boundaries(self):
        self.assertEqual(date_for("next month", "2026-01-31"), "2026-02-28")
        self.assertEqual(date_for("next month", "2028-01-31"), "2028-02-29")  # leap year
        self.assertEqual(date_for("next month", "2026-12-20"), "2027-01-20")
        self.assertEqual(date_for("in a month", "2026-03-31"), "2026-04-30")
        self.assertEqual(date_for("in 2 weeks", "2026-12-25"), "2027-01-08")
        self.assertEqual(date_for("by the end of the month", "2028-02-10"), "2028-02-29")
        self.assertEqual(date_for("end of next month", "2026-12-15"), "2027-01-31")
        self.assertEqual(date_for("next week", "2026-12-28"), "2027-01-04")

    def test_ambiguous_phrases_get_no_suggestion(self):
        for phrase in ["sometime", "at some point", "soon", "closes soon", "in the new year", "January", "in January or February",
                       "Monday or Tuesday", "summer", "when recruiting starts", "after the holidays", "in a few weeks",
                       "in 0 days", "", "   ", "next quarter", "before the deadline"]:
            self.assertIsNone(suggest_due_date(phrase, "2026-12-02"), phrase)

    def test_bad_input_is_ignored(self):
        self.assertIsNone(suggest_due_date(None, "2026-12-02"))
        self.assertIsNone(suggest_due_date("next week", "not a date"))
        self.assertIsNone(suggest_due_date("next week", None))
        self.assertIsNone(suggest_due_date("x" * 300, "2026-12-02"))

    def test_suggestion_names_its_rule(self):
        found = suggest_due_date("Next month", "2026-11-02")
        self.assertEqual((found["date"], found["rule"], found["phrase"]), ("2026-12-02", "next_month", "Next month"))
        self.assertIn("one month after", found["explanation"])


class AppIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()
        self.date = "2026-11-02"
        self.item = {"text": "Send Maya an outline", "due_date": None, "uncertainty": "", "time_window": "next month",
                     "source_id": "input", "quote": "I will send Maya an outline next month.", "category": "next_action",
                     "target_name": "Maya"}

    def tearDown(self):
        app.DB = self.previous
        self.temp.cleanup()

    def draft(self):
        with patch.object(app, "call_llm", return_value={"items": [self.item], "mode": "test fixture"}):
            return app.mutate("/api/extract", {"contact_id": "maya", "date": self.date,
                                               "text": "I will send Maya an outline next month."})

    def test_review_row_carries_suggestion_but_no_due_date(self):
        row = self.draft()["draft"]["review"][0]
        self.assertIsNone(row["due_date"])
        self.assertEqual(row["suggestion"]["date"], "2026-12-02")

    def test_approving_without_accepting_saves_no_date(self):
        draft = self.draft()
        items = [{k: v for k, v in r.items()} for r in draft["draft"]["review"]]
        app.mutate("/api/approve", {"draft_id": draft["draft_id"], "items": items})
        action = app.state()["actions"][0]
        self.assertIsNone(action["due_date"])
        self.assertEqual(action["time_window"], "next month")

    def test_approving_after_accepting_saves_the_date(self):
        draft = self.draft()
        items = draft["draft"]["review"]
        items[0]["due_date"] = items[0]["suggestion"]["date"]
        app.mutate("/api/approve", {"draft_id": draft["draft_id"], "items": items})
        self.assertEqual(app.state()["actions"][0]["due_date"], "2026-12-02")

    def test_suggestion_is_not_stored_with_saved_progress(self):
        draft = self.draft()
        app.mutate("/api/draft/save", {"draft_id": draft["draft_id"], "items": draft["draft"]["review"]})
        with app.connect() as db:
            payload = json.loads(db.execute("SELECT payload FROM drafts WHERE id=?", (draft["draft_id"],)).fetchone()["payload"])
        self.assertNotIn("suggestion", payload["review"][0])
        reopened = app.state()["pending_drafts"][0]["review"][0]
        self.assertEqual(reopened["suggestion"]["date"], "2026-12-02")

    def test_live_recompute_follows_edited_timing_and_saves_nothing(self):
        draft = self.draft()
        items = draft["draft"]["review"]
        items[0]["time_window"] = "in two weeks"
        app.mutate("/api/draft/save", {"draft_id": draft["draft_id"], "items": items})
        self.assertEqual(app.state()["pending_drafts"][0]["review"][0]["suggestion"]["date"], "2026-11-16")
        out = app.mutate("/api/suggest-date", {"time_window": "before Christmas", "date": self.date})
        self.assertEqual(out["suggestion"]["date"], "2026-12-23")
        self.assertIsNone(app.mutate("/api/suggest-date", {"time_window": "sometime", "date": self.date})["suggestion"])
        self.assertEqual(app.state()["actions"], [])

    def test_suggest_date_rejects_a_bad_note_date(self):
        with self.assertRaises(app.Problem):
            app.mutate("/api/suggest-date", {"time_window": "next week", "date": "2026-13-45"})

    def test_unaccepted_suggestion_does_not_affect_company_flags(self):
        before = {c["id"]: c["reasons"] for c in app.state()["companies"]}
        draft = self.draft()
        after = {c["id"]: c["reasons"] for c in app.state()["companies"]}
        self.assertEqual(before, after)
        self.assertTrue(draft["draft"]["review"][0]["suggestion"])

    def test_heldout_next_month_case_expects_the_rule_date(self):
        cases = json.loads((Path(app.__file__).parent / "data" / "heldout_cases.json").read_text())
        case = next(c for c in cases["cases"] if c["id"] == "next-month-window")
        expected = case["expected"][0]
        self.assertIsNone(expected["due_date"])  # the AI's own due date stays blank
        self.assertEqual(date_for(expected["time_window"], case["date"]), expected["suggested_due_date"])


if __name__ == "__main__":
    unittest.main()
