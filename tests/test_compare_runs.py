"""Issue #19: the offline tool that compares saved live runs per error type, cost and latency, and applies the pre-registered rules.

Synthetic results files only; no calls and no real run data.
"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import compare_runs as cr

SPLITS = {"d1": "development", "d2": "development", "t1": "test", "t2": "test", "g1": "guard"}


def scored(case_id, perfect=True, problems=(), missed=0, extras=0, completed=0):
    return {"id": case_id, "perfect": perfect, "expected": 2, "matched": 2 - missed, "missed": ["m"] * missed, "extras": [{"text": "x"}] * extras,
            "completed_listed": completed, "reworded": [], "corrections": 0 if perfect else 1,
            "problems": [{"type": t, "item": "i", "detail": d} for t, d in problems]}


def run(latency=3.0, cost=0.001, provider="P", finish="stop", retry=False, fallback=""):
    return {"items": [], "latency_s": latency, "diagnostics": {"finish_reason": finish, "cost": cost, "provider": provider,
                                                               "truncation_retry": retry, "fallback_reason": fallback}}


def results_file(model="m", label="x", prompt="current", dev=(10, 10), test=(7, 10), latency=3.0, cost=0.001, extra_results=(), extra_raw=None, errors=0):
    """A results file with `dev` = (perfect, runs) on development and `test` = (perfect, runs) on test."""
    results = [scored("d1", i < dev[0]) for i in range(dev[1])] + [scored("t1", i < test[0]) for i in range(test[1])] + list(extra_results)
    raw = {"d1": [run(latency, cost) for _ in range(dev[1])], "t1": [run(latency, cost) for _ in range(test[1])]}
    raw.update(extra_raw or {})
    return {"model": model, "label": label, "prompt_version": prompt, "errors": errors, "results": results, "raw_runs": raw}


class SummaryTests(unittest.TestCase):
    def test_perfect_runs_are_counted_per_split(self):
        s = cr.summarize(results_file(dev=(9, 10), test=(7, 10)), SPLITS)
        self.assertEqual(s["splits"]["development"], {"runs": 10, "perfect": 9})
        self.assertEqual(s["splits"]["test"], {"runs": 10, "perfect": 7})
        self.assertEqual((cr.share(s, "development"), cr.share(s, "test"), cr.share(s, "guard")), (90.0, 70.0, None))

    def test_error_types_missed_extras_and_completed_items_are_counted(self):
        extra = [scored("t2", False, [("uncertainty_missing", "x"), ("uncertainty_missing", "y"), ("timing_lost", "z")], missed=2, extras=1, completed=1)]
        s = cr.summarize(results_file(extra_results=extra), SPLITS)
        self.assertEqual(s["problems"], {"uncertainty_missing": 2, "timing_lost": 1})
        self.assertEqual((s["missed"], s["extras"], s["completed_listed"]), (2, 1, 1))

    def test_a_lost_date_is_not_an_invented_date(self):
        extra = [scored("t2", False, [("wrong_date", "expected 2026-11-03, got None"), ("wrong_date", "expected 2026-11-03, got 2026-11-05"),
                                      ("invented_date", "expected None, got 2026-11-09")])]
        s = cr.summarize(results_file(extra_results=extra), SPLITS)
        self.assertEqual((s["date_lost"], s["date_wrong"], s["invented_dates"]), (1, 1, 2))

    def test_truncation_errors_retries_and_fallbacks_are_counted(self):
        raw = {"t2": [{"error": 502, "message": "AI response was truncated. No review was created.", "latency_s": 40, "diagnostics": None},
                      run(finish="length"), run(retry=True), run(fallback="validation_failed")]}
        s = cr.summarize(results_file(extra_raw=raw, errors=1), SPLITS)
        self.assertEqual((s["errors"], s["truncated"], s["truncation_retries"], s["plain_json_fallbacks"]), (1, 2, 1, 1))

    def test_latency_cost_and_providers(self):
        raw = {"t2": [run(10.0, 0.01, "Slow"), run(2.0, 0.002, "Fast")]}
        s = cr.summarize(results_file(dev=(1, 1), test=(1, 1), extra_raw=raw), SPLITS)
        self.assertEqual(s["requests"], 4)
        self.assertEqual(s["latency_max"], 10.0)
        self.assertEqual(s["latency_median"], 3.0)
        self.assertAlmostEqual(s["cost_total"], 0.014)
        self.assertAlmostEqual(s["cost_per_request"], 0.0035)
        self.assertEqual(s["providers"], {"P": 2, "Slow": 1, "Fast": 1})

    def test_a_sectioned_run_counts_its_sections_diagnostics(self):
        sectioned = {"long": [{"items": [], "latency_s": 90, "diagnostics": {"cost": 0.005}, "sections": [
            {"status": "ok", "diagnostics": {"finish_reason": "length", "cost": 0.002, "provider": "A"}}, {"status": "failed", "diagnostics": {"cost": 0.003, "provider": "B"}}]}]}
        s = cr.summarize(results_file(extra_raw=sectioned), SPLITS)
        self.assertEqual(s["truncated"], 1)
        self.assertEqual(s["providers"]["A"], 1)

    def test_an_unrecorded_model_prompt_and_missing_runs_do_not_break_it(self):
        s = cr.summarize({"results": [], "raw_runs": {}}, SPLITS)
        self.assertEqual((s["model"], s["prompt_version"], s["requests"], s["cost_total"], s["latency_median"]), ("unrecorded", "unrecorded", 0, None, None))
        self.assertEqual(cr.summarize(json.loads(json.dumps(results_file(prompt="v1"))), SPLITS)["prompt_version"], "v1")

    def test_unknown_notes_are_counted_as_other_not_as_development_or_test(self):
        s = cr.summarize(results_file(extra_results=[scored("zz", True)]), SPLITS)
        self.assertEqual(s["splits"]["other"], {"runs": 1, "perfect": 1})

    def test_the_real_label_files_give_a_split_for_every_evaluation_note(self):
        found = cr.split_map()
        evaluation = json.loads((ROOT / "data" / "extraction_eval_set.json").read_text(encoding="utf-8"))["cases"]
        self.assertEqual({found[c["id"]] for c in evaluation}, {"development", "test"})
        self.assertEqual(sum(found[c["id"]] == "development" for c in evaluation), 18)
        self.assertEqual(sum(found[c["id"]] == "test" for c in evaluation), 14)


class TargetTests(unittest.TestCase):
    def passed(self, rows):
        return {name: ok for name, ok, _ in rows}

    def test_a_run_that_meets_every_target(self):
        rows = cr.check_targets(cr.summarize(results_file(dev=(9, 10), test=(8, 10)), SPLITS))
        self.assertTrue(all(ok for _, ok, _ in rows), rows)

    def test_each_target_can_fail_on_its_own(self):
        self.assertFalse(self.passed(cr.check_targets(cr.summarize(results_file(test=(6, 10)), SPLITS)))["test perfect runs at least 70%"])
        self.assertFalse(self.passed(cr.check_targets(cr.summarize(results_file(dev=(8, 10)), SPLITS)))["development perfect runs at least 85%"])
        for problem, name in (("invented_date", "zero invented or wrong dates"), ("must_not", "zero must-not hits")):
            bad = [scored("t2", False, [(problem, "x")])]
            self.assertFalse(self.passed(cr.check_targets(cr.summarize(results_file(extra_results=bad), SPLITS)))[name])
        self.assertFalse(self.passed(cr.check_targets(cr.summarize(results_file(extra_results=[scored("t2", False, completed=1)]), SPLITS)))["zero listed completed items, except the recorded exception (explicit-decline)"])
        trunc = {"t2": [{"error": 502, "message": "response was truncated", "latency_s": 1}]}
        self.assertFalse(self.passed(cr.check_targets(cr.summarize(results_file(extra_raw=trunc), SPLITS)))["no truncation errors"])

    def test_a_split_that_was_not_run_is_not_a_pass(self):
        rows = cr.check_targets(cr.summarize({"results": [scored("d1")], "raw_runs": {}}, SPLITS))
        self.assertIsNone(self.passed(rows)["test perfect runs at least 70%"])

    def test_a_lost_date_is_not_counted_as_an_invented_date(self):
        lost = [scored("t2", False, [("wrong_date", "expected 2026-11-03, got None")])]
        self.assertTrue(self.passed(cr.check_targets(cr.summarize(results_file(extra_results=lost), SPLITS)))["zero invented or wrong dates"])


class ModelRuleTests(unittest.TestCase):
    def base(self, **kw):
        return cr.summarize(results_file(model="20b", dev=(7, 10), test=(6, 10), latency=2.0, cost=0.001, **kw), SPLITS)

    def candidate(self, **kw):
        defaults = dict(model="120b", dev=(8, 10), test=(6, 10), latency=3.0, cost=0.004)
        defaults.update(kw)
        return cr.summarize(results_file(**defaults), SPLITS)

    def verdict(self, **kw):
        rows, verdict = cr.decide_model(self.base(), self.candidate(**kw))
        return rows, verdict

    def test_the_constants_are_the_ones_written_down_before_the_runs(self):
        self.assertEqual((cr.MODEL_GAIN_POINTS, cr.MODEL_LATENCY_RATIO, cr.MODEL_COST_LIMIT), (10.0, 1.5, 0.005))
        self.assertEqual((cr.TARGET_TEST, cr.TARGET_DEV), (70.0, 85.0))

    def test_a_candidate_that_meets_every_line_is_clear(self):
        rows, verdict = self.verdict()
        self.assertTrue(all(ok for _, ok, _ in rows), rows)
        self.assertTrue(verdict.startswith("clear"))

    def test_exactly_ten_points_and_exactly_the_limits_count_as_meeting_them(self):
        rows, verdict = self.verdict(latency=3.0, cost=0.005)
        self.assertTrue(verdict.startswith("clear"), rows)

    def test_less_than_ten_points_more_on_development_is_not_clear(self):
        _, verdict = self.verdict(dev=(7, 10))
        self.assertTrue(verdict.startswith("not clear"))
        rows, verdict = cr.decide_model(self.base(), cr.summarize(results_file(model="120b", dev=(79, 100), test=(6, 10), latency=3.0, cost=0.004), SPLITS))
        self.assertTrue(verdict.startswith("not clear"))

    def test_a_test_split_worse_by_more_than_the_noise_margin_is_not_clear_even_with_a_big_development_gain(self):
        _, verdict = self.verdict(dev=(10, 10), test=(1, 10))  # base has 6 of 10: five perfect runs fewer
        self.assertTrue(verdict.startswith("not clear"))

    def test_the_test_split_may_be_worse_by_about_four_perfect_runs_but_not_five(self):
        self.assertEqual(cr.MODEL_TEST_NOISE_RUNS, 4)
        rows, verdict = self.verdict(dev=(10, 10), test=(2, 10))  # four perfect runs fewer than the base's 6
        self.assertTrue(verdict.startswith("clear"), rows)
        rows, verdict = self.verdict(dev=(10, 10), test=(1, 10))
        self.assertTrue(verdict.startswith("not clear"), rows)
        test_row = next(r for r in rows if r[0].startswith("test perfect runs not worse"))
        self.assertIn("margin 40.0 points", test_row[2])

    def test_the_noise_margin_does_not_touch_the_development_gain(self):
        _, verdict = self.verdict(dev=(7, 10), test=(6, 10))  # no gain on development: still not clear
        self.assertTrue(verdict.startswith("not clear"))

    def test_the_explicit_decline_exception_is_reported_and_stays_in_the_totals(self):
        exception = [scored("g49-neg-explicit-decline", False, completed=1), scored("g49-neg-explicit-decline", False, completed=2)]
        s = cr.summarize(results_file(extra_results=exception), SPLITS)
        self.assertEqual((s["completed_listed"], s["completed_exception"], s["completed_exception_runs"]), (3, 3, 2))
        rows = cr.check_targets(s)
        target = next(r for r in rows if r[0].startswith("zero listed completed items"))
        self.assertTrue(target[1], "the recorded exception alone does not fail the target")
        self.assertIn("3 item(s) in 2 run(s) of explicit-decline, counted in the totals", target[2])
        self.assertIn("3", cr.table([s], False).split("Missed / extras / completed listed")[1].splitlines()[0], "the total still counts them")
        self.assertIn("explicit-decline exception", cr.table([s], False))

    def test_a_listed_completed_item_in_any_other_case_still_fails_beside_the_exception(self):
        mixed = [scored("g49-neg-explicit-decline", False, completed=1), scored("t2", False, completed=1)]
        target = next(r for r in cr.check_targets(cr.summarize(results_file(extra_results=mixed), SPLITS)) if r[0].startswith("zero listed completed items"))
        self.assertFalse(target[1])
        self.assertIn("1 elsewhere", target[2])

    def test_the_model_rule_does_not_count_the_exception_as_new_but_does_count_other_cases(self):
        exception = [scored("g49-neg-explicit-decline", False, completed=1)]
        _, verdict = cr.decide_model(self.base(), self.candidate(extra_results=exception))
        self.assertTrue(verdict.startswith("clear"))
        rows, verdict = cr.decide_model(self.base(), self.candidate(extra_results=[scored("t2", False, completed=1)]))
        self.assertTrue(verdict.startswith("not clear"))
        self.assertTrue(any("listed completed items" in r[0] and not r[1] for r in rows))

    def test_a_new_safeguard_failure_is_not_clear(self):
        for extra in ([scored("t2", False, [("invented_date", "x")])], [scored("t2", False, [("must_not", "x")])], [scored("t2", False, completed=1)]):
            _, verdict = self.verdict(extra_results=extra)
            self.assertTrue(verdict.startswith("not clear"), extra)
        _, verdict = self.verdict(extra_raw={"t2": [{"error": 502, "message": "AI response was truncated.", "latency_s": 1}]})
        self.assertTrue(verdict.startswith("not clear"))

    def test_a_safeguard_failure_the_base_also_had_is_not_new(self):
        bad = [scored("t2", False, [("must_not", "x")])]
        base = cr.summarize(results_file(model="20b", dev=(7, 10), test=(6, 10), latency=2.0, extra_results=bad), SPLITS)
        cand = cr.summarize(results_file(model="120b", dev=(8, 10), test=(6, 10), latency=3.0, cost=0.004, extra_results=bad), SPLITS)
        self.assertTrue(cr.decide_model(base, cand)[1].startswith("clear"))

    def test_latency_over_one_and_a_half_times_or_cost_over_the_limit_is_not_clear(self):
        self.assertTrue(self.verdict(latency=3.1)[1].startswith("not clear"))
        self.assertTrue(self.verdict(cost=0.0051)[1].startswith("not clear"))

    def test_a_missing_measure_means_cannot_decide(self):
        cand = cr.summarize({"model": "120b", "results": [scored("d1")], "raw_runs": {}}, SPLITS)
        self.assertTrue(cr.decide_model(self.base(), cand)[1].startswith("cannot decide"))


class OutputTests(unittest.TestCase):
    def test_the_table_lists_each_error_type_once_and_both_runs(self):
        a = cr.summarize(results_file(model="20b", label="control", extra_results=[scored("t2", False, [("timing_lost", "x")])]), SPLITS)
        b = cr.summarize(results_file(model="20b", label="v1", prompt="v1", extra_results=[scored("t2", False, [("uncertainty_missing", "x")])]), SPLITS)
        text = cr.table([a, b], markdown=True)
        self.assertIn("control | 20b | prompt current", text)
        self.assertIn("v1 | 20b | prompt v1", text)
        self.assertEqual(text.count("timing_lost"), 1)
        self.assertEqual(text.count("uncertainty_missing"), 1)
        self.assertTrue(text.splitlines()[1].startswith("| ---"))
        self.assertIn("Cost total / per request", cr.table([a], markdown=False))

    def test_the_check_lines_say_pass_fail_or_not_run(self):
        text = cr.checks_text([("a", True, "1"), ("b", False, "2"), ("c", None, "not run")])
        self.assertIn("pass     a", text)
        self.assertIn("FAIL     b", text)
        self.assertIn("not run  c", text)


if __name__ == "__main__":
    unittest.main()
