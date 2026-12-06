"""Issue #21, part 2: a long note is extracted section by section through /api/extract and reviewed as one draft.

These use hand-written FIXTURE replies (data/long_note_cases.json, per-section 'fixture_response') and fake providers, not a live
model. They check the wiring: when a note is split, the #31 filter, the time limits, diagnostics, partial results, the section fields in
the review, and that nothing is saved before approval. They say nothing about how well a real model extracts a long note; see
docs/evaluation.md.
"""
import contextlib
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

CASE = fixture_server.load_long_cases()[0]
NOTE = CASE["text"]
NOTE_DATE = "2026-12-01"
TIMEOUT = lambda: app.Problem(app.connection_error(TimeoutError()), 502)


def filler(length):
    """A note of exactly `length` characters made of blank-line separated paragraphs (so it can be split)."""
    paragraph = "abcdefghi " * 9 + "abcdefghi"
    count = (length - 3) // 101
    head = "\n\n".join([paragraph] * count) + "\n\n"
    return head + "z" * (length - len(head))


def item(text, category="next_action", **extra):
    return {"text": text, "category": category, "target_name": extra.pop("target_name", ""), "due_date": None, "uncertainty": "",
            "actor": "user", "time_window": "", "source_id": "input", "quote": text, **extra}


def reply(*items, **extra):
    return {"items": list(items), "complete": True, "warnings": [], "model": "test-model", "mode": "test", "seconds": 0, "attempts": 1, **extra}


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()
        self.calls = []

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def extract(self, text=NOTE, llm=None, contact="maya"):
        with patch.object(app, "call_llm", llm or fixture_server.fixture_llm), patch.object(fixture_server, "LONG_NOTES", True):
            return app.mutate("/api/extract", {"contact_id": contact, "date": NOTE_DATE, "text": text})

    def counting(self, make=None):
        def fake(kind, sources, reference_date):
            self.calls.append((kind, [dict(s) for s in sources], reference_date))
            return make(len(self.calls), sources) if make else reply()
        return fake

    def counts(self):
        with app.connect() as db:
            return {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("notes", "actions", "contacts", "drafts")}


class ThresholdTests(Base):
    def test_a_note_of_exactly_4000_characters_is_one_ordinary_call(self):
        text = filler(4000)
        self.assertEqual((len(text), app.LONG_NOTE_CHARS), (4000, 4000))
        result = self.extract(text, self.counting())
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0][1][0]["text"], text)
        self.assertNotIn("sections", result)
        self.assertNotEqual(result.get("response_mode"), "sectioned")

    def test_a_note_of_4001_characters_is_split(self):
        text = filler(4001)
        result = self.extract(text, self.counting())
        self.assertGreaterEqual(len(self.calls), 2)
        self.assertEqual(result["response_mode"], "sectioned")
        self.assertTrue(all(c[1][0]["id"] == "input" for c in self.calls))
        self.assertEqual("".join(c[1][0]["text"] for c in self.calls).replace("\n", "").replace(" ", ""),
                         text.replace("\n", "").replace(" ", ""))

    def test_a_short_note_is_unchanged_end_to_end(self):
        case = fixture_server.load_cases()[0]
        result = self.extract(case["text"])
        self.assertEqual(result["response_mode"], "fixture")
        self.assertNotIn("sections", result)
        for row in result["draft"]["review"]:
            self.assertFalse({"section", "reference_date", "possible_duplicate_of"} & set(row))
        for found in result["items"]:
            self.assertFalse({"section", "reference_date", "possible_duplicate_of"} & set(found))

    def test_a_long_note_that_cannot_be_split_takes_the_ordinary_call(self):
        one = [{"label": "Start of note", "text": filler(4500), "start": 0, "end": 4500, "date": None}]
        with patch.object(app, "split_note", return_value=one):
            result = self.extract(filler(4500), self.counting())
        self.assertEqual(len(self.calls), 1)
        self.assertNotIn("sections", result)

    def test_a_short_note_with_several_conversations_stays_one_call(self):
        text = "2026-11-03 Coffee with Maya\nI will send the outline.\n\n2026-11-10 Call with Eli\nI will ask for the checklist."
        self.extract(text, self.counting())
        self.assertEqual(len(self.calls), 1)


class FixtureNoteTests(Base):
    def test_the_long_fixture_note_is_near_the_limit_and_has_six_sections(self):
        self.assertGreater(len(NOTE), 11000)
        self.assertLessEqual(len(NOTE), 12000)
        self.assertEqual(len(app.split_note(NOTE)), 6)

    def test_every_proposal_carries_its_section_and_reference_date(self):
        result = self.extract()
        self.assertEqual(result["response_mode"], "sectioned")
        self.assertEqual(len(result["items"]), 24)
        self.assertTrue(result["complete"])
        for row in result["draft"]["review"]:
            self.assertTrue(row["section"] and row["reference_date"])
        labels = {r["section"].split(" (also")[0] for r in result["draft"]["review"]}
        self.assertEqual(labels, {s["label"] for s in CASE["sections"]})
        self.assertEqual([s["reference_date"] for s in result["sections"]],
                         ["2026-11-03", "2026-11-10", NOTE_DATE, "2026-11-24", "2026-11-27", "2026-11-30"])

    def test_an_exact_repeat_is_merged_and_credited_to_both_sections(self):
        review = self.extract()["draft"]["review"]
        eli = [r for r in review if r["text"].startswith("Ask Eli for the exception-handling checklist")]
        self.assertEqual(len(eli), 1)
        self.assertIn("(also in: 2026-11-30 Recap of open items)", eli[0]["section"])

    def test_similar_proposals_are_both_kept_with_a_warning_and_a_badge(self):
        result = self.extract()
        dana = [r for r in result["draft"]["review"] if "Dana" in r["text"] and "application deadline" in r["text"]]
        self.assertEqual(len(dana), 2)
        self.assertTrue(all(r.get("possible_duplicate_of") for r in dana))
        self.assertIn(dana[1]["text"], dana[0]["possible_duplicate_of"])
        self.assertEqual(sum("Possible duplicate across sections" in w for w in result["warnings"]), 1)

    def test_a_section_without_its_own_year_is_read_against_the_note_date_and_says_so(self):
        result = self.extract()
        self.assertTrue(any("without their own full date" in w and "November 17" in w for w in result["warnings"]))
        undated = next(s for s in result["sections"] if s["label"].startswith("November 17"))
        self.assertEqual((undated["reference_date"], undated["date_source"]), (NOTE_DATE, "note"))

    def test_the_date_suggestion_uses_the_sections_own_date(self):
        review = {r["text"]: r for r in self.extract()["draft"]["review"]}
        own = review["Send Maya the summary I promised"]        # "this week", section dated 2026-11-24 (a Tuesday)
        self.assertEqual((own["reference_date"], own["suggestion"]["date"]), ("2026-11-24", "2026-11-27"))
        undated = review["Email Dana my resume"]                 # "by Friday", no section date: the note date 2026-12-01
        self.assertEqual((undated["reference_date"], undated["suggestion"]["date"]), (NOTE_DATE, "2026-12-04"))

    def test_nothing_is_saved_before_approval(self):
        before = self.counts()
        self.extract()
        after = self.counts()
        self.assertEqual({k: after[k] - before[k] for k in before}, {"notes": 0, "actions": 0, "contacts": 0, "drafts": 1})

    def test_selected_sectioned_proposals_can_be_approved(self):
        result = self.extract()
        review = result["draft"]["review"]
        with patch.object(app, "call_llm", fixture_server.fixture_llm):
            out = app.mutate("/api/approve", {"draft_id": result["draft_id"], "items": [review[0], review[6]]})
        self.assertEqual(out["saved"], 2)
        self.assertEqual(self.counts()["actions"], 2)


class CompletedFilterTests(Base):
    def test_completed_items_are_dropped_per_section_so_they_do_not_use_the_cap(self):
        def make(number, sources):
            done = [item(f"Thanked person {number}-{n}", "completed_context") for n in range(40)]
            return reply(item(f"Real step {number}"), *done, item(f"Possible promise {number}", "completed_context", _future_promise=True))

        result = self.extract(NOTE, self.counting(make))
        texts = [i["text"] for i in result["items"]]
        self.assertEqual(len(texts), 12)
        self.assertFalse(any(t.startswith("Thanked") for t in texts))
        self.assertEqual(sum(t.startswith("Real step") for t in texts), 6)
        self.assertEqual(sum(t.startswith("Possible promise") for t in texts), 6)
        self.assertNotIn("More than", " ".join(result["warnings"]))

    def test_the_filter_runs_again_on_the_merged_result(self):
        with patch.object(app, "extract_in_sections", return_value={**reply(item("Done already", "completed_context"), item("Do this")), "sections": []}):
            result = self.extract()
        self.assertEqual([i["text"] for i in result["items"]], ["Do this"])


class LimitTests(Base):
    def run_sections(self, llm, clock=None):
        kwargs = {"clock": clock} if clock else {}
        return app.extract_in_sections({"id": "input", "text": NOTE, "date": NOTE_DATE}, llm=llm, **kwargs)

    def statuses(self, result):
        return [s["status"] for s in result["sections"]]

    def test_the_constants_are_180_seconds_and_two_timeouts_in_a_row(self):
        self.assertEqual((app.SECTION_TOTAL_SECONDS, app.SECTION_TIMEOUT_STREAK), (180, 2))

    def test_no_new_section_starts_after_180_seconds(self):
        ticks = iter([0, 0, 500, 500, 500, 500, 500, 500, 500, 500])
        result = self.run_sections(self.counting(lambda n, s: reply(item(f"Step {n}"))), clock=lambda: next(ticks))
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.statuses(result), ["ok"] + ["not run"] * 5)
        self.assertFalse(result["complete"])
        self.assertTrue(any(w.startswith("Stopped before Nov 10, 2026") and "180 seconds" in w for w in result["warnings"]))
        self.assertEqual([i["text"] for i in result["items"]], ["Step 1"])

    def test_two_timeouts_in_a_row_stop_the_rest(self):
        def make(number, sources):
            if number in (2, 3):
                raise TIMEOUT()
            return reply(item(f"Step {number}"))

        result = self.run_sections(self.counting(make))
        self.assertEqual(len(self.calls), 3)
        self.assertEqual(self.statuses(result), ["ok", "failed", "failed", "not run", "not run", "not run"])
        self.assertTrue(any("2 timeouts in a row" in w for w in result["warnings"]))
        self.assertFalse(result["complete"])

    def test_a_success_between_timeouts_resets_the_count(self):
        def make(number, sources):
            if number in (2, 4, 5):
                raise TIMEOUT()
            return reply(item(f"Step {number}"))

        result = self.run_sections(self.counting(make))
        self.assertEqual(len(self.calls), 5)
        self.assertEqual(self.statuses(result), ["ok", "failed", "ok", "failed", "failed", "not run"])

    def test_other_failures_do_not_count_as_timeouts(self):
        def make(number, sources):
            if number in (2, 3, 4):
                raise app.Problem("AI returned unreadable JSON. Save the note or add manual items; no actions were saved.", 502)
            return reply(item(f"Step {number}"))

        result = self.run_sections(self.counting(make))
        self.assertEqual(len(self.calls), 6)
        self.assertEqual(self.statuses(result), ["ok", "failed", "failed", "failed", "ok", "ok"])

    def test_a_quota_error_still_stops_everything(self):
        def make(number, sources):
            if number == 2:
                raise app.Problem("AI quota/rate limit reached. Wait before retrying.", 429)
            return reply(item(f"Step {number}"))

        result = self.run_sections(self.counting(make))
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.statuses(result), ["ok", "failed", "not run", "not run", "not run", "not run"])

    def test_a_timeout_is_recognised_by_the_apps_own_message(self):
        self.assertTrue(app._is_timeout(TIMEOUT()))
        self.assertFalse(app._is_timeout(app.Problem("AI response was truncated.", 502)))


class PartialResultTests(Base):
    def test_one_failed_section_keeps_the_others_and_says_which_is_missing(self):
        with patch.object(fixture_server, "FAIL_SECTIONS", {4}):
            result = self.extract()
        self.assertEqual(len(result["items"]), 21)
        self.assertFalse(result["complete"])
        failed = [s for s in result["sections"] if s["status"] == "failed"]
        self.assertEqual([s["label"] for s in failed], ["2026-11-24 Follow-up call with Maya Chen"])
        self.assertIn("did not respond", failed[0]["message"])
        self.assertTrue(any("could not be extracted" in w and "2026-11-24 Follow-up call" in w for w in result["warnings"]))
        self.assertEqual(sum(s["status"] == "ok" for s in result["sections"]), 5)
        self.assertEqual(len(result["draft"]["review"]), 21)

    def test_two_failed_sections_in_a_row_stop_the_rest_with_a_message(self):
        with patch.object(fixture_server, "FAIL_SECTIONS", {3, 4}):
            result = self.extract()
        self.assertEqual([s["status"] for s in result["sections"]], ["ok", "ok", "failed", "failed", "not run", "not run"])
        self.assertTrue(any("2 timeouts in a row" in w for w in result["warnings"]))
        self.assertTrue(result["items"])
        self.assertTrue(all(i["section"].startswith(("2026-11-03", "Nov 10")) for i in result["items"]))

    def test_every_section_failing_raises_the_first_error_and_saves_no_draft(self):
        before = self.counts()
        with patch.object(fixture_server, "FAIL_SECTIONS", {1, 2, 3, 4, 5, 6}):
            with self.assertRaises(app.Problem) as raised:
                self.extract()
        self.assertEqual(raised.exception.status, 502)
        self.assertIn("did not respond", str(raised.exception))
        self.assertEqual(self.counts(), before)


class DiagnosticsTests(Base):
    def test_each_section_keeps_compact_diagnostics_and_the_result_adds_them_up(self):
        def make(number, sources):
            return reply(item(f"Step {number}"), diagnostics={"calls": 2 if number == 3 else 1, "truncation_retry": number == 3,
                         "network_retry": "dns" if number == 5 else "", "fallback_reason": "", "finish_reason": "stop", "provider": "TestProvider",
                         "total_tokens": 100, "cost": 0.5, "max_tokens": 6000, "started_at": "2026-12-01T00:00:00Z",
                         "note_text": "x" * 200})

        result = app.extract_in_sections({"id": "input", "text": NOTE, "date": NOTE_DATE}, llm=self.counting(make))
        total = result["diagnostics"]
        self.assertEqual((total["sections"], total["calls"], total["truncation_retries"], total["network_retries"]), (6, 7, 1, 1))
        self.assertEqual((total["total_tokens"], total["finish_reasons"]), (600, ["stop"]))
        self.assertAlmostEqual(total["cost"], 3.0)
        self.assertNotIn("max_tokens", total)
        for record in result["sections"]:
            self.assertNotIn("started_at", record["diagnostics"])
            self.assertNotIn("note_text", record["diagnostics"])
            self.assertEqual(record["diagnostics"]["provider"], "TestProvider")

    def test_a_failed_section_keeps_the_diagnostics_of_its_error(self):
        def make(number, sources):
            if number == 2:
                problem = TIMEOUT()
                problem.diagnostics = {"calls": 1, "finish_reason": None, "network_retry": "reset"}
                raise problem
            return reply(item(f"Step {number}"))

        result = app.extract_in_sections({"id": "input", "text": NOTE, "date": NOTE_DATE}, llm=self.counting(make))
        failed = next(s for s in result["sections"] if s["status"] == "failed")
        self.assertEqual(failed["diagnostics"]["network_retry"], "reset")
        self.assertEqual(result["diagnostics"]["network_retries"], 1)

    def test_no_diagnostics_in_the_replies_means_no_diagnostics_in_the_result(self):
        result = app.extract_in_sections({"id": "input", "text": NOTE, "date": NOTE_DATE}, llm=self.counting())
        self.assertNotIn("diagnostics", result)

    def test_diagnostics_never_hold_note_or_model_text(self):
        kept = app._compact_diagnostics({"calls": 1, "provider": "P", "reply": "y" * 61, "items": [1], "note": {"a": 1}, "ok": True})
        self.assertEqual(kept, {"calls": 1, "provider": "P", "ok": True})
        self.assertIsNone(app._compact_diagnostics(None))


class TimingPerSectionTests(Base):
    """Issue #42 in sections: a timing phrase is checked against the section sent, not the whole note."""

    def sections(self):
        return app.split_note(NOTE)

    def validated(self, section_text, phrase):
        found = {"text": "Email Dana my resume", "category": "next_action", "target_name": "Dana", "due_date": None, "uncertainty": "",
                 "actor": "user", "time_window": phrase, "source_id": "input", "quote": "I will email Dana my resume by Friday."}
        dana = next(s for s in self.sections() if "email Dana my resume" in s["text"])
        sources = [{"id": "input", "text": section_text or dana["text"]}]
        out = app.validate_output("extract", {"items": [found], "complete": True, "warnings": []}, sources, NOTE_DATE)
        return out[0]

    def test_a_phrase_in_its_own_section_is_kept(self):
        self.assertEqual(self.validated(None, "by Friday")["time_window"], "by Friday")

    def test_a_phrase_that_only_appears_in_another_section_is_removed(self):
        quote = "\nI will email Dana my resume by Friday."
        own = self.validated(self.sections()[0]["text"] + quote, "sometime in January")      # the phrase is in this text
        self.assertEqual(own["time_window"], "sometime in January")
        elsewhere = self.validated(self.sections()[1]["text"] + quote, "sometime in January")  # it is only in section 1 of the note
        self.assertEqual(elsewhere["time_window"], "")
        self.assertIn("Timing phrase was not found", elsewhere["uncertainty"])


class InvisibleCharacterTests(Base):
    """A file saved by PowerShell or Notepad can start with a byte-order mark (U+FEFF); zero-width characters can come from other
    editors. Found in the #21 browser check: the first heading was hidden, so the first section became 'Start of note'."""

    BOM, ZWSP, ZWNJ, WJ, LRM = (chr(c) for c in (0xFEFF, 0x200B, 0x200C, 0x2060, 0x200E))

    def first(self, text):
        section = app.split_note(text)[0]
        return section["label"], section["date"]

    def test_clean_note_text_removes_whitespace_and_invisible_characters_at_both_ends_only(self):
        self.assertEqual(app.clean_note_text(self.BOM + "  hello  "), "hello")
        self.assertEqual(app.clean_note_text(self.ZWSP + self.BOM + "\n hello world " + self.WJ + self.LRM), "hello world")
        self.assertEqual(app.clean_note_text("a" + self.BOM + "b"), "a" + self.BOM + "b")
        self.assertEqual(app.clean_note_text(""), "")
        self.assertEqual(app.clean_note_text(None), None)
        self.assertEqual(app.clean_note_text(5), 5)

    def test_split_note_finds_the_first_heading_behind_an_invisible_character(self):
        clean = self.first(NOTE)
        self.assertEqual(clean[0], "2026-11-03 Coffee chat with Maya Chen (Northstar Labs)")
        for lead in (self.BOM, self.ZWSP, self.ZWNJ + self.WJ, self.LRM, "\n\n" + self.BOM, self.BOM + "  "):
            with self.subTest(lead=lead.encode("unicode_escape")):
                text = lead + NOTE
                self.assertEqual(self.first(text), clean)
                self.assertEqual(len(app.split_note(text)), 6)

    def test_an_invisible_character_at_a_later_heading_does_not_merge_two_conversations(self):
        text = NOTE.replace("\n2026-11-24 Follow-up", "\n" + self.BOM + "2026-11-24 Follow-up")
        sections = app.split_note(text)
        self.assertEqual(len(sections), 6)
        self.assertEqual(sections[3]["label"], "2026-11-24 Follow-up call with Maya Chen")
        self.assertEqual(sections[3]["date"].isoformat(), "2026-11-24")

    def test_every_quote_still_comes_from_the_note_as_pasted(self):
        text = self.BOM + NOTE
        for section in app.split_note(text):
            self.assertEqual(text[section["start"]:section["end"]], section["text"])

    def test_input_note_removes_a_leading_byte_order_mark_and_zero_width_characters(self):
        note = app.input_note({"text": self.BOM + self.ZWSP + "  " + NOTE + "  " + self.WJ, "date": "2026-12-01"})
        self.assertEqual(note["text"], NOTE.strip())
        with self.assertRaises(app.Problem):
            app.input_note({"text": self.BOM + self.ZWSP + " \n ", "date": "2026-12-01"})
        with self.assertRaises(app.Problem):
            app.input_note({"text": 5, "date": "2026-12-01"})

    def test_a_note_pasted_with_a_byte_order_mark_is_extracted_with_its_first_section_intact(self):
        result = self.extract(self.BOM + NOTE)
        self.assertEqual(result["response_mode"], "sectioned")
        self.assertEqual(len(result["items"]), 24)
        self.assertEqual([s["status"] for s in result["sections"]], ["ok"] * 6)
        self.assertEqual(result["sections"][0]["label"], "2026-11-03 Coffee chat with Maya Chen (Northstar Labs)")
        self.assertEqual(result["sections"][0]["reference_date"], "2026-11-03")

    def test_the_note_is_saved_without_the_mark_and_a_clean_paste_is_the_same_note(self):
        body = {"contact_id": "maya", "date": NOTE_DATE}
        first = app.mutate("/api/save-note", {**body, "text": self.BOM + NOTE})
        self.assertFalse(first["reused"])
        with app.connect() as db:
            stored = db.execute("SELECT text FROM notes WHERE id=?", (first["note_id"],)).fetchone()[0]
        self.assertFalse(stored.startswith(self.BOM))
        self.assertTrue(stored.startswith("2026-11-03"))
        again = app.mutate("/api/save-note", {**body, "text": NOTE})
        self.assertTrue(again["reused"])
        self.assertEqual(again["note_id"], first["note_id"])

    def test_a_note_saved_earlier_with_a_mark_is_still_found(self):
        old = self.BOM + NOTE.strip()
        with app.connect() as db:
            db.execute("INSERT INTO notes VALUES(?,?,?,?)", ("saved-old", "maya", NOTE_DATE, old))
            db.execute("INSERT INTO note_metadata VALUES(?,?)", ("saved-old", 1))
        again = app.mutate("/api/save-note", {"contact_id": "maya", "date": NOTE_DATE, "text": NOTE})
        self.assertTrue(again["reused"])
        self.assertEqual(again["note_id"], "saved-old")


class NotePlanTests(Base):
    """/api/note-plan tells the page, before the slow request, how a note will be read. No AI call and nothing is saved."""

    def plan(self, text, date=NOTE_DATE):
        return app.mutate("/api/note-plan", {"contact_id": "maya", "date": date, "text": text})

    def test_the_long_fixture_note_is_planned_in_six_sections_with_the_time_limit(self):
        plan = self.plan(NOTE)
        self.assertTrue(plan["long"])
        self.assertEqual(plan["sections"], [s["label"] for s in CASE["sections"]])
        self.assertEqual(plan["seconds_limit"], 180)

    def test_a_note_of_4000_characters_or_fewer_has_no_plan(self):
        self.assertEqual(self.plan(filler(4000)), {"long": False, "sections": [], "seconds_limit": 180})
        self.assertEqual(self.plan("A short note."), {"long": False, "sections": [], "seconds_limit": 180})

    def test_a_note_of_4001_characters_is_planned(self):
        plan = self.plan(filler(4001))
        self.assertTrue(plan["long"])
        self.assertGreaterEqual(len(plan["sections"]), 2)

    def test_a_long_note_that_cannot_be_split_has_no_plan(self):
        one = [{"label": "Start of note", "text": filler(4500), "start": 0, "end": 4500, "date": None}]
        with patch.object(app, "split_note", return_value=one):
            self.assertFalse(self.plan(filler(4500))["long"])

    def test_the_plan_matches_what_extraction_does(self):
        plan = self.plan(NOTE)
        result = self.extract()
        self.assertEqual(plan["sections"], [s["label"] for s in result["sections"]])
        self.assertEqual(self.plan(self.BOM_NOTE)["sections"], plan["sections"])

    BOM_NOTE = chr(0xFEFF) + NOTE

    def test_planning_makes_no_ai_call_and_saves_nothing(self):
        before = self.counts()
        with patch.object(app, "call_llm", side_effect=AssertionError("the plan must not call the model")):
            self.plan(NOTE)
        self.assertEqual(self.counts(), before)

    def test_an_empty_note_or_a_future_date_is_refused_like_any_extraction(self):
        for text, date in (("   ", NOTE_DATE), (NOTE, "2999-01-01"), (5, NOTE_DATE)):
            with self.subTest(date=date), self.assertRaises(app.Problem):
                self.plan(text, date)

    def test_the_page_uses_the_same_threshold_and_has_somewhere_to_show_the_message(self):
        source = (app.ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertEqual(int(re.search(r"const LONG_NOTE_CHARS = (\d+);", source).group(1)), app.LONG_NOTE_CHARS)
        self.assertIn('id="extract-progress"', (app.ROOT / "static" / "index.html").read_text(encoding="utf-8"))


class FixtureServerTests(unittest.TestCase):
    def test_the_flags_exist_and_default_off(self):
        parser = fixture_server.make_parser()
        args = parser.parse_args([])
        self.assertEqual((args.with_long_notes, args.fail_section, args.print_long_note), (False, "", False))
        args = parser.parse_args(["--with-long-notes", "--fail-section", "3,4"])
        self.assertEqual((args.with_long_notes, args.fail_section), (True, "3,4"))

    def test_fail_section_needs_with_long_notes_and_numbers(self):
        for argv, message in ((["--fail-section", "3"], "needs --with-long-notes"), (["--with-long-notes", "--fail-section", "x"], "section numbers")):
            with self.subTest(argv=argv), patch.object(sys, "argv", ["fixture_server.py", *argv]), \
                    contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
                fixture_server.main()
            self.assertIn(message, err.getvalue())

    def test_print_long_note_prints_the_note_and_exits_without_a_server(self):
        out = io.StringIO()
        with patch.object(sys, "argv", ["fixture_server.py", "--print-long-note"]), contextlib.redirect_stdout(out):
            fixture_server.main()
        self.assertEqual(out.getvalue().rstrip("\n"), NOTE)

    def test_without_the_flag_a_section_is_unknown_to_the_fixture(self):
        section = app.split_note(NOTE)[0]
        with patch.object(fixture_server, "LONG_NOTES", False), self.assertRaises(app.Problem):
            fixture_server.fixture_llm("extract", [{"id": "input", "text": section["text"]}], "2026-11-03")

    def test_every_stand_in_quote_is_an_exact_excerpt_of_its_section(self):
        for section in app.split_note(NOTE):
            replies = {s["label"]: s["fixture_response"] for s in CASE["sections"]}
            for found in replies[section["label"]]["items"]:
                self.assertIn(found["quote"], section["text"])

    def test_the_long_note_file_is_allowed_by_gitignore(self):
        lines = (app.ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("!data/long_note_cases.json", lines)


if __name__ == "__main__":
    unittest.main()
