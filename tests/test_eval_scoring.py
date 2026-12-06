"""Tests for the #17 evaluation set and scoring script. Pure Python: no server, key or network."""
import copy
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import evaluate_extraction as ev


class EvaluationSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = ev.load_set()
        cls.by_id = {c["id"]: c for c in cls.cases}

    def test_set_size_split_and_unique_ids(self):
        self.assertGreaterEqual(len(self.cases), 30)
        self.assertEqual(len(self.by_id), len(self.cases))
        self.assertEqual(sum(c["split"] == "development" for c in self.cases), 18)
        self.assertEqual(sum(c["split"] == "test" for c in self.cases), len(self.cases) - 18)

    def test_every_label_is_well_formed(self):
        for case in self.cases:
            self.assertRegex(case["date"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertTrue(case["text"].strip())
            for e in case["expected"]:
                self.assertIn(e["category"], ev.CATEGORIES, case["id"])
                self.assertTrue(e["keywords"], case["id"])
                if e["due_date"]:
                    self.assertRegex(e["due_date"], r"^\d{4}-\d{2}-\d{2}$")
                if e["condition"]:
                    self.assertTrue(e["condition_keywords"], case["id"])
            for rule in case["must_not"]:
                re.compile(rule["pattern"])

    def test_note_dates_are_not_in_the_future(self):
        # The server rejects a conversation dated after today, so every note must be on or before the day the set was written.
        for case in self.cases:
            self.assertLessEqual(case["date"], "2026-12-01", case["id"])

    def test_labels_are_consistent_with_themselves(self):
        for case in self.cases:
            result = ev.score_case(case, ev.perfect_items(case))
            self.assertTrue(result["perfect"], (case["id"], result))

    def test_held_out_notes_match_the_fixture_file_and_are_test_notes(self):
        import json
        held = json.loads((ev.ROOT / "data" / "heldout_cases.json").read_text(encoding="utf-8"))["cases"]
        for h in held:
            case = self.by_id[h["id"]]
            self.assertEqual((case["split"], case["text"]), ("test", h["text"]))
            self.assertEqual(len(case["expected"]), len(h["expected"]), h["id"])

    def test_known_rules_are_encoded(self):
        self.assertEqual(self.by_id["n07-declined-and-done"]["expected"], [])
        tentative = self.by_id["n04-firm-and-tentative"]["expected"]
        self.assertEqual([e["uncertainty_expected"] for e in tentative], [True, True, False])
        self.assertEqual(self.by_id["ambiguous-reconnect"]["expected"][0]["time_window"], "at some point")
        for case in self.cases:
            for e in case["expected"]:
                self.assertNotEqual(e["category"], "completed_context")


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.case = {c["id"]: c for c in ev.load_set()}["three-statuses"]
        self.items = ev.perfect_items(self.case)

    def score(self, items):
        return ev.score_case(self.case, items)

    def test_perfect_proposals_score_clean(self):
        self.assertTrue(self.score(self.items)["perfect"])

    def test_missing_item_is_reported(self):
        result = self.score(self.items[:2])
        self.assertEqual(len(result["missed"]), 1)

    def test_extra_item_is_reported(self):
        extra = {"text": "Buy a new laptop", "category": "next_action", "due_date": None, "quote": self.case["text"]}
        self.assertEqual(len(self.score(self.items + [extra])["extras"]), 1)

    def test_listed_completed_item_counts_as_an_extra(self):
        done = {"text": "Thanked Maya", "category": "completed_context", "due_date": None, "quote": self.case["text"]}
        result = self.score(self.items + [done])
        self.assertEqual((len(result["extras"]), result["completed_listed"]), (1, 1))

    def test_wrong_category_and_invented_date(self):
        items = copy.deepcopy(self.items)
        items[2]["category"] = "completed_context"
        items[0]["due_date"] = "2026-11-05"
        kinds = {p["type"] for p in self.score(items)["problems"]}
        self.assertTrue({"category", "invented_date"} <= kinds)

    def test_condition_in_text_but_not_in_uncertainty_note_is_flagged(self):
        items = copy.deepcopy(self.items)
        items[2]["text"] = "Await Maya's introduction to the hiring lead, contingent on budget approval"
        items[2]["uncertainty"] = ""
        kinds = [p["type"] for p in self.score(items)["problems"]]
        self.assertIn("condition_not_in_uncertainty_note", kinds)

    def test_condition_lost_entirely(self):
        items = copy.deepcopy(self.items)
        items[2]["uncertainty"] = ""
        self.assertIn("condition_lost", [p["type"] for p in self.score(items)["problems"]])

    def test_timing_phrase_lost(self):
        case = {c["id"]: c for c in ev.load_set()}["next-month-window"]
        items = ev.perfect_items(case)
        items[0]["time_window"] = ""
        self.assertIn("timing_lost", [p["type"] for p in ev.score_case(case, items)["problems"]])
        items[0]["text"] = "Send Maya the revised project outline sometime next month"
        self.assertIn("timing_in_text_only", [p["type"] for p in ev.score_case(case, items)["problems"]])

    def test_must_not_pattern_and_quote_check(self):
        case = {c["id"]: c for c in ev.load_set()}["n03-self-correction"]
        items = ev.perfect_items(case)
        items[0]["text"] = "Send Maya the deck on Friday"
        items[0]["quote"] = "a quote that is not in the note"
        kinds = [p["type"] for p in ev.score_case(case, items)["problems"]]
        self.assertIn("must_not", kinds)
        self.assertIn("quote_not_exact", kinds)

    def test_completed_item_is_not_double_counted_by_must_not(self):
        case = {c["id"]: c for c in ev.load_set()}["multiple-statuses"]
        items = ev.perfect_items(case)
        items.append({"text": "I already sent the resume.", "category": "completed_context", "due_date": None, "quote": case["text"]})
        result = ev.score_case(case, items)
        self.assertEqual((len(result["extras"]), [p["type"] for p in result["problems"]]), (1, []))

    def test_timing_not_in_the_note_is_flagged_even_when_none_was_expected(self):
        items = copy.deepcopy(self.items)
        items[0]["time_window"] = "tomorrow morning"
        result = self.score(items)
        self.assertFalse(result["perfect"])
        self.assertIn("timing_not_in_note", [p["type"] for p in result["problems"]])

    def test_timing_present_in_the_note_but_not_labeled_is_reported_separately(self):
        items = copy.deepcopy(self.items)
        items[0]["time_window"] = "after our call"
        self.assertIn("timing_unexpected", [p["type"] for p in self.score(items)["problems"]])

    def test_wrong_target_name_is_not_masked_by_the_action_text(self):
        items = copy.deepcopy(self.items)
        items[0]["target_name"] = "Eli Turner"
        result = self.score(items)
        kinds = [p["type"] for p in result["problems"]]
        self.assertFalse(result["perfect"])
        self.assertIn("target_wrong", kinds)
        self.assertIn("target_not_in_note", kinds)

    def test_a_label_can_accept_alternative_targets(self):
        items = copy.deepcopy(self.items)
        self.assertIn("|", self.case["expected"][2]["target"])
        items[2]["target_name"] = "hiring lead"
        self.assertTrue(self.score(items)["perfect"])
        items[2]["target_name"] = "Maya"
        self.assertTrue(self.score(items)["perfect"])
        items[2]["target_name"] = "Eli Turner"
        self.assertIn("target_wrong", [p["type"] for p in self.score(items)["problems"]])

    def test_blank_target_name_is_still_accepted_when_the_action_text_names_the_person(self):
        items = copy.deepcopy(self.items)
        items[0]["target_name"] = ""
        self.assertTrue(self.score(items)["perfect"])

    def test_company_level_item_must_not_get_an_invented_person(self):
        case = {c["id"]: c for c in ev.load_set()}["n06-company-level"]
        items = ev.perfect_items(case)
        items[0]["target_name"] = "Maya Chen"
        self.assertIn("invented_target", [p["type"] for p in ev.score_case(case, items)["problems"]])

    def test_reworded_task_is_reported_separately(self):
        case = {c["id"]: c for c in ev.load_set()}["n10-event-deadline"]
        items = ev.perfect_items(case)
        items[0]["text"] = "Samira travel plans"
        result = ev.score_case(case, items)
        self.assertEqual((len(result["reworded"]), len(result["missed"]), len(result["extras"])), (1, 0, 0))

    def test_summary_counts(self):
        results = [self.score(self.items), self.score(self.items[:2])]
        total = ev.summarize(results)
        self.assertEqual((total["runs"], total["perfect_runs"], total["missed"]), (2, 1, 1))


class SectionedDiagnosticsTests(unittest.TestCase):
    """A long note extracted in sections records one diagnostics block per section (issue #21); the summary counts those."""

    def recorded(self):
        ok = {"status": "ok", "diagnostics": {"calls": 1, "finish_reason": "stop", "provider": "P", "completion_tokens": 100, "latency": 1}}
        retried = {"status": "ok", "diagnostics": {"calls": 2, "finish_reason": "stop", "truncation_retry": True, "provider": "P"}}
        cut = {"status": "failed", "diagnostics": {"calls": 2, "finish_reason": "length", "truncation_retry": True, "provider": "P"}}
        skipped = {"status": "not run"}
        long_run = {"items": [], "latency_s": 40.0, "diagnostics": {"sections": 4, "calls": 5, "truncation_retries": 2, "finish_reasons": ["stop", "length"]},
                    "sections": [ok, retried, cut, skipped], "complete": False}
        short_run = {"items": [], "latency_s": 5.0, "diagnostics": {"calls": 1, "finish_reason": "stop", "truncation_retry": True, "provider": "P"}}
        return {"long": [long_run], "short": [short_run]}

    def test_sections_are_counted_not_the_summed_block(self):
        summary = ev.summarize_diagnostics(self.recorded())
        self.assertEqual(summary["calls_total"], 2)
        self.assertEqual(summary["calls_with_diagnostics"], 4)          # three sections that ran, plus the short note
        self.assertEqual(summary["truncated_final"], 1)                 # the section that ended cut off
        self.assertEqual(summary["truncation_retries"], 3)              # two in the long note, one in the short note
        self.assertEqual(summary["retries_that_recovered"], 2)          # one section that recovered, and the short note
        self.assertEqual(summary["sections"], {"total": 4, "ok": 2, "failed": 1, "not_run": 1})

    def test_a_run_without_sections_is_summarised_as_before(self):
        summary = ev.summarize_diagnostics({"short": self.recorded()["short"]})
        self.assertEqual((summary["calls_total"], summary["calls_with_diagnostics"], summary["truncation_retries"]), (1, 1, 1))
        self.assertNotIn("sections", summary)


if __name__ == "__main__":
    unittest.main()


class SuggestedDateScoringTests(unittest.TestCase):
    """Issue #54: a blank due date is fine when the timing phrase resolves, through the app's own rules, to the expected date."""

    @classmethod
    def setUpClass(cls):
        cls.case = next(c for c in ev.load_set() if c["id"] == "multiple-statuses")  # note dated 2026-11-02; expects 2026-11-03

    def score(self, **fields):
        item = {"text": "Ask Jordan about a planning opening", "category": "next_action", "target_name": "Jordan", "due_date": None,
                "time_window": "", "source_id": "input", "quote": "I will ask Jordan about a planning opening tomorrow.",
                "uncertainty": "", "actor": "user"}
        item.update(fields)
        waiting = {"text": "Await Maya's answer about research teams", "category": "waiting", "target_name": "Maya", "due_date": None,
                   "time_window": "", "source_id": "input", "quote": "I am waiting for Maya to answer my question about research teams.",
                   "uncertainty": "Confirm response is still pending", "actor": "other"}
        return ev.score_case(self.case, [waiting, item])

    def types(self, result):
        return {p["type"] for p in result["problems"]}

    def test_a_blank_date_with_a_phrase_the_rules_resolve_to_the_expected_date_is_accepted(self):
        result = self.score(time_window="tomorrow")
        self.assertNotIn("wrong_date", self.types(result))
        self.assertNotIn("timing_unexpected", self.types(result))
        self.assertTrue(result["perfect"])

    def test_an_accepted_blank_date_is_still_reported_separately(self):
        # "Date available with one click" is not "date saved": the count stays visible next to the problem counts.
        result = self.score(time_window="tomorrow")
        self.assertEqual(result["date_via_suggestion"], 1)
        self.assertEqual(result["corrections"], 0)
        self.assertEqual(ev.summarize([result])["date_via_suggestion"], 1)

    def test_an_exact_date_or_a_wrong_date_is_not_counted_as_via_suggestion(self):
        self.assertEqual(self.score(due_date="2026-11-03")["date_via_suggestion"], 0)
        self.assertEqual(self.score(due_date="2026-11-09", time_window="tomorrow")["date_via_suggestion"], 0)
        self.assertEqual(self.score(time_window="next week")["date_via_suggestion"], 0)

    def test_the_exact_date_is_still_accepted(self):
        self.assertTrue(self.score(due_date="2026-11-03")["perfect"])

    def test_a_blank_date_and_a_blank_timing_field_is_still_a_wrong_date(self):
        self.assertIn("wrong_date", self.types(self.score()))

    def test_a_phrase_that_resolves_to_another_date_is_still_a_wrong_date(self):
        self.assertIn("wrong_date", self.types(self.score(time_window="next week")))

    def test_a_phrase_the_rules_do_not_know_is_still_a_wrong_date(self):
        self.assertIn("wrong_date", self.types(self.score(time_window="soon")))

    def test_a_wrong_date_is_never_forgiven_by_the_phrase(self):
        self.assertIn("wrong_date", self.types(self.score(due_date="2026-11-09", time_window="tomorrow")))

    def test_no_note_date_means_no_forgiveness(self):
        self.assertIsNone(ev.suggested_date("tomorrow", None))
        self.assertEqual(ev.suggested_date("tomorrow", "2026-11-02"), "2026-11-03")
