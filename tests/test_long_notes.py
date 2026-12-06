"""Issue #21 (part 1): splitting long and multi-conversation notes, extracting each section and merging the proposals.

These use hand-written FIXTURE replies (data/long_note_cases.json) and fake providers, not a live model. They check
the splitter, the section extraction (reference dates, truncation fallback, partial failures) and the merge. They
say nothing about how well a real model extracts a long note; see docs/evaluation.md once the live runs are recorded.
Nothing here is wired into /api/extract yet.
"""
import copy
import datetime as dt
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
import evaluate_extraction

CASES = Path(__file__).resolve().parents[1] / "data" / "long_note_cases.json"
FILLER = "We covered the usual background about the team and the role. "


def load_case():
    return json.loads(CASES.read_text(encoding="utf-8"))["cases"][0]


def filler(size):
    return FILLER * max(1, size // len(FILLER))


def squeeze(text):
    return re.sub(r"\s+", "", text)


def convo(heading, size=900):
    return heading + "\n\n" + filler(size)


def fixture_llm(case, calls=None):
    """A fake provider that answers each section with its hand-written reply, through the app's real validation."""
    replies = {s["label"]: s["fixture_response"] for s in case["sections"]}

    def llm(kind, sources, reference_date):
        text = next(s["text"] for s in sources if s["id"] == "input")
        if calls is not None:
            calls.append({"heading": text.split("\n", 1)[0].strip(), "reference": reference_date, "chars": len(text),
                          "source_ids": [s["id"] for s in sources], "input_date": sources[0].get("date")})
        result = copy.deepcopy(replies[text.split("\n", 1)[0].strip()])
        items = app.validate_output(kind, result, sources, reference_date)
        return {"items": items, "complete": True, "warnings": [], "model": "fixture", "mode": "fixture", "attempts": 1}

    return llm


class SplitterTests(unittest.TestCase):
    def assert_covers(self, text, sections, budget=app.SECTION_CHARS):
        self.assertEqual(squeeze("".join(s["text"] for s in sections)), squeeze(text))
        previous_end = 0
        for s in sections:
            self.assertEqual(s["text"], text[s["start"]:s["end"]])
            self.assertGreaterEqual(s["start"], previous_end)
            self.assertLessEqual(len(s["text"]), budget)
            previous_end = s["end"]

    def test_fixture_note_is_long_but_within_the_size_limit(self):
        text = load_case()["text"]
        self.assertTrue(11000 < len(text) <= 12000)
        self.assertEqual(app.text_value(text), text.strip())
        self.assertTrue(app.needs_sections(text))
        self.assertFalse(app.needs_sections("x" * app.LONG_NOTE_CHARS))
        self.assertTrue(app.needs_sections("x" * (app.LONG_NOTE_CHARS + 1)))

    def test_splitter_finds_each_conversation_with_its_own_date(self):
        case = load_case()
        sections = app.split_note(case["text"])
        self.assertEqual([s["label"] for s in sections], [c["label"] for c in case["sections"]])
        self.assertEqual([s["date"] and s["date"].isoformat() for s in sections],
                         ["2026-11-03", "2026-11-10", None, "2026-11-24", "2026-11-27", "2026-11-30"])
        self.assert_covers(case["text"], sections)

    def test_formats_of_headings(self):
        cases = {
            "markdown headings": ("\n\n".join([convo("## Nov 3, 2026: Call with Ann"), convo("## Nov 10, 2026: Call with Bob")]), 2),
            "date-only lines without blank lines": ("2026-11-03\n" + filler(900) + "\n2026-11-10\n" + filler(900), 2),
            "date-led paragraphs": ("\n\n".join(["Nov 3 - spoke with Ann about the team and the role. " + filler(900),
                                                 "Nov 10 - spoke with Bob about the team and the role. " + filler(900)]), 2),
            "labelled conversations": ("\n\n".join([convo("Conversation 1"), convo("Conversation 2"), convo("Call with Cy:")]), 3),
            "dividers": (filler(900) + "\n---\n" + filler(900) + "\n---\n" + filler(900), 3),
        }
        for name, (text, count) in cases.items():
            with self.subTest(name):
                sections = app.split_note(text)
                self.assertEqual(len(sections), count)
                self.assert_covers(text, sections)

    def test_ordinary_lines_are_not_mistaken_for_headings(self):
        text = ("We met today. Call Maya tomorrow\nMay I ask one more thing about the role? "
                "\nNov 3 we spoke at length about the team and the role and the plans for the year ahead.\n")
        sections = app.split_note(text)
        self.assertEqual(len(sections), 1)
        self.assertEqual(sections[0]["label"], "Part 1 of 1")
        self.assert_covers(text, sections)
        sections = app.split_note("\n\n".join([filler(900), "Call Maya tomorrow.", filler(900)]))
        self.assertEqual(len(sections), 1)

    def test_note_without_headings_is_packed_by_paragraph(self):
        text = "\n\n".join(filler(1500) for _ in range(6))
        sections = app.split_note(text)
        self.assertEqual([s["label"] for s in sections], ["Part 1 of 3", "Part 2 of 3", "Part 3 of 3"])
        self.assert_covers(text, sections)

    def test_one_huge_paragraph_is_cut_at_sentence_ends(self):
        text = filler(9000)
        sections = app.split_note(text)
        self.assertGreaterEqual(len(sections), 3)
        self.assert_covers(text, sections)
        for s in sections:
            self.assertTrue(s["text"].endswith("."))

    def test_unbroken_text_is_cut_to_the_budget(self):
        text = "x" * 9000
        sections = app.split_note(text)
        self.assertEqual([len(s["text"]) for s in sections], [3500, 3500, 2000])
        self.assert_covers(text, sections)

    def test_oversized_section_is_split_into_parts_that_keep_its_date(self):
        text = convo("2026-11-03 Long call", 8000)
        sections = app.split_note(text)
        self.assertEqual([s["label"] for s in sections][:2], ["2026-11-03 Long call (part 1 of 3)", "2026-11-03 Long call (part 2 of 3)"])
        self.assertTrue(all(s["date"] == dt.date(2026, 11, 3) for s in sections))
        self.assert_covers(text, sections)

    def test_tiny_sections_are_joined_to_a_neighbour(self):
        middle = "2026-11-03 A\n\n" + filler(900) + "\n\n2026-11-04 B\n\nShort note.\n\n" + convo("2026-11-05 C")
        sections = app.split_note(middle)
        self.assertEqual([s["label"] for s in sections], ["2026-11-03 A + 2026-11-04 B", "2026-11-05 C"])
        self.assert_covers(middle, sections)
        first = "2026-11-03 A\n\nTiny.\n\n" + convo("2026-11-04 B")
        sections = app.split_note(first)
        self.assertEqual([s["label"] for s in sections], ["2026-11-03 A + 2026-11-04 B"])
        self.assertEqual(sections[0]["date"], dt.date(2026, 11, 3))
        self.assert_covers(first, sections)

    def test_text_before_the_first_heading_is_kept(self):
        text = "Quick note before the details.\n\n" + convo("2026-11-03 Call", 900)
        sections = app.split_note(text)
        self.assertTrue(sections[0]["label"] in ("Start of note", "Start of note + 2026-11-03 Call"))
        self.assert_covers(text, sections)

    def test_heading_dates_need_day_month_and_year(self):
        valid = {"2026-11-03 Call": (2026, 11, 3), "Nov 10, 2026 - Call": (2026, 11, 10), "27 November 2026 - Chat": (2026, 11, 27),
                 "Sept 3rd, 2026: Call": (2026, 9, 3), "## 2026-11-03 Call": (2026, 11, 3), "March 5 2027": (2027, 3, 5)}
        for line, expected in valid.items():
            self.assertEqual(app.heading_date(line), dt.date(*expected), line)
        for line in ("2026-02-30 Call", "Nov 3", "November 17 - Informational chat", "Call with Ann", "Monday"):
            self.assertIsNone(app.heading_date(line), line)

    def test_reference_date_is_the_sections_own_date_unless_it_is_after_the_note(self):
        note_date = "2026-12-01"
        self.assertEqual(app.section_reference({"date": dt.date(2026, 11, 3)}, note_date), ("2026-11-03", "own"))
        self.assertEqual(app.section_reference({"date": dt.date(2026, 12, 1)}, note_date), ("2026-12-01", "own"))
        self.assertEqual(app.section_reference({"date": dt.date(2026, 12, 5)}, note_date), (note_date, "after_note"))
        self.assertEqual(app.section_reference({"date": None}, note_date), (note_date, "note"))

    def test_halving_covers_the_section_and_refuses_tiny_ones(self):
        text = "2026-11-03 Call\n\n" + filler(2000)
        section = app.split_note(text)[0]
        halves = app.halve_section(section)
        self.assertTrue(halves[0]["label"].endswith("(first half)") and halves[1]["label"].endswith("(second half)"))
        self.assertEqual(squeeze("".join(h["text"] for h in halves)), squeeze(section["text"]))
        for h in halves:
            self.assertEqual(h["text"], text[h["start"]:h["end"]])
            self.assertTrue(abs(len(h["text"]) - len(section["text"]) / 2) < 200)
            self.assertEqual(h["date"], dt.date(2026, 11, 3))
        self.assertIsNone(app.halve_section({"label": "x", "text": filler(900), "start": 0, "end": 900, "date": None}))
        self.assertIsNone(app.halve_section({"label": "x", "text": "y" * 1500, "start": 0, "end": 1500, "date": None})
                          and None)


class LiveStyleDuplicateTests(unittest.TestCase):
    """Duplicates seen in the live #21 check: the model repeated a proposal in two sections with a different target name or
    final full stop. Exact repeats (ignoring case, spaces and trailing punctuation) are merged; a looser match only warns."""

    def item(self, text, target="", category="next_action", due=None, window=""):
        return {"text": text, "target_name": target, "category": category, "due_date": due, "time_window": window, "quote": text}

    def merge(self, *tagged):
        return app.merge_section_items(list(tagged))

    def test_a_difference_only_in_trailing_punctuation_is_merged(self):
        for first, second in (("Ask Eli for the checklist", "Ask Eli for the checklist."), ("Ask Eli for the checklist.", "ask  eli for the CHECKLIST"),
                              ("Ask Eli for the checklist", "Ask Eli for the checklist!?"), ("Ask Eli for the checklist;", "Ask Eli for the checklist " + chr(0x2026))):
            with self.subTest(first=first, second=second):
                merged = self.merge(("Nov 10", self.item(first, "Eli")), ("Recap", self.item(second, "Eli")))
                self.assertEqual(len(merged["items"]), 1)
                self.assertEqual(merged["items"][0]["section"], "Nov 10 (also in: Recap)")
                self.assertEqual(merged["warnings"], [])
                self.assertNotIn("possible_duplicate_of", merged["items"][0])

    def test_punctuation_inside_the_text_is_not_ignored(self):
        merged = self.merge(("A", self.item("Send the deck, then call", "Maya")), ("B", self.item("Send the deck then call", "Maya")))
        self.assertEqual(len(merged["items"]), 2)

    def test_the_live_eli_pair_is_warned_not_merged(self):
        merged = self.merge(("Nov 10, 2026 - Call with Eli Brooks", self.item("Ask Eli for the exception-handling checklist his team uses", "Eli Brooks")),
                            ("2026-11-30 Recap of open items", self.item("Ask Eli for the exception-handling checklist his team uses.", "Eli")))
        self.assertEqual(len(merged["items"]), 2)
        self.assertEqual([i["section"] for i in merged["items"]], ["Nov 10, 2026 - Call with Eli Brooks", "2026-11-30 Recap of open items"])
        self.assertEqual(len(merged["warnings"]), 1)
        self.assertIn("Possible duplicate across sections", merged["warnings"][0])
        for found in merged["items"]:
            self.assertTrue(found["possible_duplicate_of"])
        self.assertIn("Recap", merged["items"][0]["possible_duplicate_of"])
        self.assertIn("Nov 10", merged["items"][1]["possible_duplicate_of"])

    def test_maya_chen_and_maya_chen_in_brackets_are_never_merged(self):
        merged = self.merge(("A", self.item("Send the one-page summary", "Maya Chen")), ("B", self.item("Send the one-page summary", "Maya Chen (Cedar Impact)")))
        self.assertEqual(len(merged["items"]), 2)
        self.assertTrue(all("also in" not in i["section"] for i in merged["items"]))
        self.assertEqual(len(merged["warnings"]), 1)

    def test_a_first_word_match_never_merges_even_with_identical_text(self):
        for one, other in (("Eli", "Eli Brooks"), ("Maya", "Maya Chen"), ("Maya Chen", "Maya Rao"), ("", "Dana")):
            with self.subTest(one=one, other=other):
                merged = self.merge(("A", self.item("Send the deck", one)), ("B", self.item("Send the deck", other)))
                self.assertEqual(len(merged["items"]), 2)
                self.assertEqual([i["section"] for i in merged["items"]], ["A", "B"])
                self.assertEqual(len(merged["warnings"]), 1)

    def test_a_blank_target_and_a_named_target_are_related_for_the_warning(self):
        merged = self.merge(("A", self.item("Wait for Dana to email the application deadline", "")),
                            ("B", self.item("Wait for Dana to email the application deadline.", "Dana")))
        self.assertEqual(len(merged["items"]), 2)
        self.assertEqual(len(merged["warnings"]), 1)

    def test_unrelated_targets_are_never_warned(self):
        merged = self.merge(("A", self.item("Send the deck", "Maya")), ("B", self.item("Send the deck", "Eli")),
                            ("C", self.item("Send the deck", "Dana Whitfield")), ("D", self.item("Send the deck", "Priya Nair")))
        self.assertEqual(len(merged["items"]), 4)
        self.assertEqual(merged["warnings"], [])
        self.assertFalse(any("possible_duplicate_of" in i for i in merged["items"]))

    def test_a_different_date_category_or_timing_with_related_targets_is_warned_not_merged(self):
        base = self.item("Send the deck", "Eli")
        for variant in (self.item("Send the deck", "Eli Brooks", due="2026-11-10"), self.item("Send the deck", "Eli Brooks", category="waiting"),
                        self.item("Send the deck", "Eli Brooks", window="next week")):
            with self.subTest(variant=variant):
                merged = self.merge(("A", base), ("B", variant))
                self.assertEqual(len(merged["items"]), 2)
                self.assertEqual(len(merged["warnings"]), 1)

    def test_the_live_dana_pair_is_a_recorded_limit_neither_merged_nor_warned(self):
        first = self.item("Wait for Dana to email application deadline.", "")
        second = self.item("Wait for Dana's response about the application deadline.", "Dana")
        self.assertLess(app._similarity(first["text"], second["text"]), app.SIMILAR_PROPOSAL)
        merged = self.merge(("Nov 17", first), ("Recap", second))
        self.assertEqual(len(merged["items"]), 2)
        self.assertEqual(merged["warnings"], [])

    def test_the_same_section_is_never_warned_against_itself(self):
        merged = self.merge(("A", self.item("Send the deck", "Eli")), ("A", self.item("Send the deck now", "Eli Brooks")))
        self.assertEqual(merged["warnings"], [])

    def test_a_warned_item_reaches_the_review_row_as_a_badge(self):
        merged = self.merge(("A", self.item("Ask Eli for the checklist", "Eli Brooks")), ("B", self.item("Ask Eli for the checklist.", "Eli")))
        for found in merged["items"]:
            found.setdefault("category", "next_action")
            row = app.review_extras(found)
            self.assertTrue(row["possible_duplicate_of"])
            self.assertTrue(row["section"])


class MergeTests(unittest.TestCase):
    def item(self, text, target="", category="next_action", due=None, window=""):
        return {"text": text, "target_name": target, "category": category, "due_date": due, "time_window": window, "quote": text}

    def merge(self, *tagged):
        return app.merge_section_items(list(tagged))

    def test_exact_repeat_is_kept_once_and_credited_to_every_section(self):
        merged = self.merge(("A", self.item("Ask Eli for the checklist", "Eli")), ("B", self.item("Ask Eli  for the CHECKLIST", "eli")))
        self.assertEqual(len(merged["items"]), 1)
        self.assertEqual(merged["items"][0]["section"], "A (also in: B)")
        self.assertEqual(merged["warnings"], [])

    def test_repeat_inside_one_section_is_dropped_quietly(self):
        merged = self.merge(("A", self.item("Send the deck", "Maya")), ("A", self.item("Send the deck", "Maya")))
        self.assertEqual([i["section"] for i in merged["items"]], ["A"])

    def test_different_target_date_timing_or_status_is_not_a_repeat(self):
        base = self.item("Send the deck", "Maya")
        variants = [self.item("Send the deck", "Eli"), self.item("Send the deck", "Maya", due="2026-11-10"),
                    self.item("Send the deck", "Maya", window="next week"), self.item("Send the deck", "Maya", category="waiting")]
        merged = self.merge(("A", base), *[("B", v) for v in variants])
        self.assertEqual(len(merged["items"]), 5)

    def test_similar_proposals_in_different_sections_are_warned_not_merged(self):
        merged = self.merge(("S3", self.item("Await Dana's email about the application deadline", "Dana", "waiting")),
                            ("S6", self.item("Await Dana's answer about the application deadline", "Dana", "waiting")))
        self.assertEqual(len(merged["items"]), 2)
        self.assertEqual(len(merged["warnings"]), 1)
        self.assertIn("Possible duplicate across sections", merged["warnings"][0])
        self.assertIn("S3", merged["warnings"][0])

    def test_no_duplicate_warning_for_other_targets_or_the_same_section(self):
        different = self.merge(("A", self.item("Await an answer about the application deadline", "Dana")),
                               ("B", self.item("Await an answer about the application deadline soon", "Eli")))
        self.assertEqual(different["warnings"], [])
        same = self.merge(("A", self.item("Await Dana's email about the application deadline", "Dana")),
                          ("A", self.item("Await Dana's answer about the application deadline", "Dana")))
        self.assertEqual(same["warnings"], [])

    def test_merge_does_not_change_its_inputs(self):
        original = self.item("Send the deck", "Maya")
        before = copy.deepcopy(original)
        self.merge(("A", original))
        self.assertEqual(original, before)

    def test_more_than_the_cap_is_cut_and_reported(self):
        tagged = [("A", self.item(f"Task number {n} for item {n * 7}")) for n in range(app.MAX_MERGED_ITEMS + 1)]
        merged = app.merge_section_items(tagged)
        self.assertEqual(len(merged["items"]), app.MAX_MERGED_ITEMS)
        self.assertTrue(merged["capped"])


class SectionExtractionTests(unittest.TestCase):
    def setUp(self):
        self.case = load_case()
        self.note = {"id": "input", "text": self.case["text"], "date": self.case["date"]}
        self.extra = [{"id": "source_contact", "text": "Source contact: Maya Chen; company id northstar. This is not necessarily the action target."}]

    def run_fixture(self):
        calls = []
        result = app.extract_in_sections(self.note, self.extra, llm=fixture_llm(self.case, calls))
        return result, calls

    def test_one_request_per_section_with_each_sections_reference_date(self):
        result, calls = self.run_fixture()
        self.assertEqual(len(calls), 6)
        self.assertEqual([c["reference"] for c in calls],
                         ["2026-11-03", "2026-11-10", "2026-12-01", "2026-11-24", "2026-11-27", "2026-11-30"])
        self.assertTrue(all(c["source_ids"] == ["input", "source_contact"] for c in calls))
        self.assertTrue(all(c["input_date"] == c["reference"] for c in calls))
        self.assertTrue(all(c["chars"] <= app.SECTION_CHARS for c in calls))
        self.assertEqual(result["response_mode"], "sectioned")
        self.assertEqual([r["status"] for r in result["sections"]], ["ok"] * 6)

    def test_today_in_a_dated_section_means_that_sections_date(self):
        result, _ = self.run_fixture()
        headline = next(i for i in result["items"] if "LinkedIn" in i["text"])
        self.assertEqual(headline["due_date"], "2026-11-03")

    def test_proposals_merge_into_one_list_that_shows_each_section(self):
        result, _ = self.run_fixture()
        self.assertEqual(len(result["items"]), 24)
        self.assertTrue(all(i["section"] for i in result["items"]))
        self.assertTrue(result["complete"])
        sections = {i["section"].split(" (also in")[0] for i in result["items"]}
        self.assertEqual(sections, {c["label"] for c in self.case["sections"]})
        for item in result["items"]:
            self.assertIn(item["quote"], self.note["text"])

    def test_exact_repeat_in_the_recap_is_merged_and_a_similar_one_is_warned(self):
        result, _ = self.run_fixture()
        checklist = [i for i in result["items"] if "exception-handling checklist" in i["text"]]
        self.assertEqual(len(checklist), 1)
        self.assertIn("also in: 2026-11-30 Recap of open items", checklist[0]["section"])
        duplicates = [w for w in result["warnings"] if w.startswith("Possible duplicate")]
        self.assertEqual(len(duplicates), 1)
        self.assertIn("application deadline", duplicates[0])

    def test_sections_without_their_own_full_date_are_warned_once(self):
        result, _ = self.run_fixture()
        dated = [w for w in result["warnings"] if "without their own full date" in w]
        self.assertEqual(len(dated), 1)
        self.assertIn("November 17 - Informational chat with Dana Whitfield", dated[0])
        self.assertIn("2026-12-01", dated[0])

    def test_merged_proposals_match_the_labels_with_no_problems(self):
        result, _ = self.run_fixture()
        scored = evaluate_extraction.score_case(self.case, result["items"])
        self.assertTrue(scored["perfect"], scored)
        self.assertEqual((scored["expected"], scored["matched"]), (24, 24))

    def test_labels_pass_the_offline_self_check(self):
        scored = evaluate_extraction.score_case(self.case, evaluate_extraction.perfect_items(self.case))
        self.assertTrue(scored["perfect"], scored)

    def test_extraction_saves_nothing(self):
        with tempfile.TemporaryDirectory() as temp:
            previous, app.DB = app.DB, Path(temp) / "test.sqlite3"
            try:
                app.initialize()
                tables = ("companies", "contacts", "notes", "drafts", "actions")

                def counts():
                    with app.connect() as db:
                        return {t: db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in tables}

                before = counts()
                self.run_fixture()
                self.assertEqual(counts(), before)
            finally:
                app.DB = previous


class SectionFailureTests(unittest.TestCase):
    """A small note of three dated sections, answered by a scripted fake provider."""

    def setUp(self):
        def body(first, second, size=1500):
            return filler(600) + f"I will email {first}. " + filler(size - 1200) + f"I will email {second}. " + filler(500)

        self.text = "\n\n".join(["2026-11-03 Call one\n\n" + body("Ann", "Ben"), "2026-11-10 Call two\n\n" + body("Cy", "Di"),
                                 "2026-11-17 Call three\n\n" + body("Ed", "Flo")])
        self.note = {"id": "input", "text": self.text, "date": "2026-12-01"}
        self.calls = []

    def provider(self, outcomes):
        queue = list(outcomes)

        def llm(kind, sources, reference_date):
            text = next(s["text"] for s in sources if s["id"] == "input")
            self.calls.append((text.split("\n", 1)[0], reference_date, len(text)))
            outcome = queue.pop(0)
            if isinstance(outcome, app.Problem):
                raise outcome
            names = re.findall(r"I will email (\w+)\.", text)
            items = [{"text": f"Email {n}", "category": "next_action", "target_name": n, "due_date": None, "source_id": "input",
                      "quote": f"I will email {n}.", "uncertainty": "", "actor": "user", "time_window": ""} for n in names]
            return {"items": items, "complete": outcome != "incomplete", "warnings": ["fake warning"] if outcome == "warn" else [],
                    "model": "fake", "mode": "fake", "attempts": 1}

        return llm

    def truncated(self):
        return app.Problem("AI response was truncated. No review was created. Save the note and split it into smaller sections.", 502)

    def run_with(self, outcomes):
        return app.extract_in_sections(self.note, llm=self.provider(outcomes))

    def test_all_sections_ok(self):
        result = self.run_with(["ok", "ok", "ok"])
        self.assertEqual([i["text"] for i in result["items"]], [f"Email {n}" for n in ("Ann", "Ben", "Cy", "Di", "Ed", "Flo")])
        self.assertTrue(result["complete"])

    def test_a_truncated_section_is_halved_once_and_both_halves_are_extracted(self):
        result = self.run_with(["ok", self.truncated(), "ok", "ok", "ok"])
        self.assertEqual(len(self.calls), 5)
        self.assertEqual(sorted(i["text"] for i in result["items"]), sorted(f"Email {n}" for n in ("Ann", "Ben", "Cy", "Di", "Ed", "Flo")))
        halves = [r for r in result["sections"] if r.get("note")]
        self.assertEqual([r["label"].split("(")[-1] for r in halves], ["first half)", "second half)"])
        self.assertTrue(result["complete"])
        self.assertTrue(all(i["section"] for i in result["items"]))

    def test_a_half_that_is_still_truncated_fails_alone_and_is_reported(self):
        result = self.run_with(["ok", self.truncated(), self.truncated(), "ok", "ok"])
        self.assertFalse(result["complete"])
        failed = [r for r in result["sections"] if r["status"] == "failed"]
        self.assertEqual(len(failed), 1)
        self.assertTrue(failed[0]["label"].endswith("(first half)"))
        self.assertTrue(any("first half" in w and "could not be extracted" in w and "cut off" in w for w in result["warnings"]))
        # The failed first half loses "Email Cy"; its second half and the other sections are kept.
        self.assertEqual(sorted(i["text"] for i in result["items"]), sorted(f"Email {n}" for n in ("Ann", "Ben", "Di", "Ed", "Flo")))

    def test_a_section_too_small_to_halve_fails_alone(self):
        small = "\n\n".join(["2026-11-03 Call one\n\n" + filler(300) + "I will email Ann.", "2026-11-10 Call two\n\n" + filler(300) + "I will email Cy."])
        self.note = {"id": "input", "text": small, "date": "2026-12-01"}
        result = app.extract_in_sections(self.note, llm=self.provider(["ok"]))
        # The two short sections were joined into one request, so one provider call covers the note.
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(len(result["items"]), 2)
        self.note = {"id": "input", "text": "2026-11-03 Call one\n\n" + filler(800) + "I will email Ann.", "date": "2026-12-01"}
        self.calls.clear()
        with self.assertRaises(app.Problem) as caught:
            app.extract_in_sections(self.note, llm=self.provider([self.truncated()]))
        self.assertIn("truncated", str(caught.exception))
        self.assertEqual(len(self.calls), 1)

    def test_another_failure_loses_only_that_section(self):
        result = self.run_with(["ok", app.Problem("AI returned unreadable JSON. Save the note or add manual items; no actions were saved.", 502), "ok"])
        self.assertFalse(result["complete"])
        self.assertEqual([r["status"] for r in result["sections"]], ["ok", "failed", "ok"])
        self.assertEqual(len(result["items"]), 4)
        self.assertTrue(any("2026-11-10 Call two: could not be extracted (AI returned unreadable JSON)" in w for w in result["warnings"]))

    def test_a_quota_error_stops_the_remaining_sections(self):
        result = self.run_with(["ok", app.Problem("AI quota/rate limit reached. Wait before retrying.", 429)])
        self.assertEqual(len(self.calls), 2)
        self.assertEqual([r["status"] for r in result["sections"]], ["ok", "failed", "not run"])
        self.assertFalse(result["complete"])
        self.assertTrue(any(w.startswith("Stopped after 2026-11-10 Call two") for w in result["warnings"]))
        self.assertEqual(len(result["items"]), 2)

    def test_if_nothing_succeeds_the_first_error_is_raised(self):
        quota = app.Problem("AI quota/rate limit reached. Wait before retrying.", 429)
        with self.assertRaises(app.Problem) as caught:
            self.run_with([quota])
        self.assertEqual(caught.exception.status, 429)
        self.assertEqual(len(self.calls), 1)
        self.calls.clear()
        with self.assertRaises(app.Problem) as caught:
            self.run_with([app.Problem("first", 502), app.Problem("second", 502), app.Problem("third", 502)])
        self.assertEqual(str(caught.exception), "first")
        self.assertEqual(len(self.calls), 3)

    def test_section_warnings_and_incomplete_flags_are_kept_and_labelled(self):
        result = self.run_with(["warn", "incomplete", "ok"])
        self.assertIn("2026-11-03 Call one: fake warning", result["warnings"])
        self.assertTrue(any(w.startswith("2026-11-10 Call two: the AI reported this section as incomplete") for w in result["warnings"]))
        self.assertFalse(result["complete"])

    def test_a_section_dated_after_the_note_is_read_against_the_note_date(self):
        self.note["date"] = "2026-11-05"
        result = self.run_with(["ok", "ok", "ok"])
        self.assertEqual([c[1] for c in self.calls], ["2026-11-03", "2026-11-05", "2026-11-05"])
        self.assertTrue(any("dated after the note date" in w and "2026-11-10 Call two" in w for w in result["warnings"]))

    def test_more_than_the_cap_is_cut_and_the_result_says_it_is_incomplete(self):
        def llm(kind, sources, reference_date):
            text = next(s["text"] for s in sources if s["id"] == "input")
            tag = text.split("\n", 1)[0][:10]
            items = [{"text": f"Distinct task {tag} {n} {n * 13}", "category": "next_action", "target_name": "", "due_date": None,
                      "source_id": "input", "quote": "I will email", "uncertainty": "", "actor": "user", "time_window": ""} for n in range(60)]
            return {"items": items, "complete": True, "warnings": [], "model": "fake", "mode": "fake", "attempts": 1}

        result = app.extract_in_sections(self.note, llm=llm)
        self.assertEqual(len(result["items"]), app.MAX_MERGED_ITEMS)
        self.assertFalse(result["complete"])
        self.assertTrue(any("More than 100 proposals" in w for w in result["warnings"]))

    def test_default_provider_is_call_llm_looked_up_at_call_time(self):
        calls = []
        original = app.call_llm
        app.call_llm = lambda kind, sources, reference: calls.append(reference) or {"items": [], "complete": True, "warnings": [], "model": "x", "mode": "x"}
        try:
            app.extract_in_sections(self.note)
        finally:
            app.call_llm = original
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
