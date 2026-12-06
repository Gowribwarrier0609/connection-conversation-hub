"""AI-authored deterministic application tests. Provider fixtures are NOT live AI."""
import datetime as dt
import io
import json
from pathlib import Path
import tempfile
import socket
import ssl
import unittest
from unittest.mock import patch
import urllib.error
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


class AppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()
        self.date = dt.date.today().isoformat()
        self.text = "I agreed to send Maya an outline. No deadline was set."
        self.item = {"text": "Send Maya an outline", "due_date": None, "uncertainty": "No deadline stated", "source_id": "input", "quote": "I agreed to send Maya an outline.", "category": "next_action", "target_name": "Maya"}

    def tearDown(self):
        app.DB = self.previous
        self.temp.cleanup()

    def draft(self):
        # A controlled provider fixture tests approval semantics, not extraction quality.
        with patch.object(app, "call_llm", return_value={"items": [self.item], "mode": "test fixture"}):
            return app.mutate("/api/extract", {"contact_id": "maya", "date": self.date, "text": self.text})["draft_id"]

    def test_seed_has_all_three_flag_cases_and_unflagged_control(self):
        companies = {c["id"]: c for c in app.state()["companies"]}
        self.assertEqual(len(companies["harbor"]["reasons"]), 2)
        self.assertEqual(len(companies["orbit"]["reasons"]), 1)
        self.assertEqual(len(companies["cedar"]["reasons"]), 1)
        self.assertEqual(companies["northstar"]["reasons"], [])
        self.assertEqual(companies["maple"]["reasons"], [])

    def test_recent_record_prevents_no_networking_flags(self):
        today = dt.date.today()
        company = {"priority": 1, "deadline": today.isoformat()}
        self.assertEqual(app.attention(company, [today.isoformat()], today), [])

    def test_deadline_boundaries_and_expired_deadline(self):
        today = dt.date(2026, 11, 2)
        for delta, expected in [(0, True), (14, True), (15, False), (-1, False)]:
            c = {"priority": 2, "deadline": (today+dt.timedelta(days=delta)).isoformat()}
            self.assertEqual(bool(app.attention(c, [], today)), expected)

    def test_stale_boundary(self):
        today = dt.date.today()
        c = {"priority": 2, "deadline": None}
        for days, expected in [(30, False), (31, True)]:
            self.assertEqual(bool(app.attention(c, [(today-dt.timedelta(days=days)).isoformat()], today)), expected)

    def test_contact_scoped_retrieval_and_history_ablation(self):
        with app.connect() as db:
            sources = app.contact_context(db, "maya")
            no_history = app.contact_context(db, "maya", False)
        self.assertTrue(any(s["id"] == "note:maya-2" for s in sources))
        self.assertFalse(any("samira" in s["id"] or "eli-1" in s["id"] for s in sources))
        self.assertEqual(len(no_history), 2)

    def test_extract_does_not_save_note_or_action(self):
        before = app.state()
        self.draft()
        after = app.state()
        self.assertEqual(before["notes"], after["notes"])
        self.assertEqual(after["actions"], [])

    def test_discard_does_not_change_tracker(self):
        before = app.state()
        app.mutate("/api/discard", {"draft_id": self.draft()})
        self.assertEqual(before["notes"], app.state()["notes"])
        self.assertEqual(app.state()["actions"], [])

    def test_approval_persists_edits_and_is_not_repeatable(self):
        draft = self.draft()
        body = {"draft_id": draft, "items": [{"index": 0, "text": "Edited: send evaluation outline", "due_date": self.date}]}
        self.assertEqual(app.mutate("/api/approve", body)["saved"], 1)
        # Fresh connection/state demonstrates actual database write, not browser memory.
        self.assertEqual(app.state()["actions"][0]["text"], "Edited: send evaluation outline")
        with self.assertRaises(app.Problem) as e:
            app.mutate("/api/approve", body)
        self.assertEqual(e.exception.status, 409)
        self.assertEqual(len(app.state()["actions"]), 1)

    def test_invalid_approval_rolls_back_all_writes(self):
        draft = self.draft()
        with self.assertRaises(app.Problem):
            app.mutate("/api/approve", {"draft_id": draft, "items": [{"index": 9, "text": "bad", "due_date": None}]})
        self.assertEqual(app.state()["actions"], [])
        self.assertEqual(len(app.state()["notes"]), 4)

    def test_no_action_draft_can_save_only_note(self):
        with patch.object(app, "call_llm", return_value={"items": [], "mode": "test fixture"}):
            draft = app.mutate("/api/extract", {"contact_id": "maya", "text": "No next steps agreed.", "date": self.date})["draft_id"]
        self.assertEqual(app.mutate("/api/approve", {"draft_id": draft, "items": []})["saved"], 0)
        self.assertEqual(len(app.state()["notes"]), 5)

    def test_unknown_source_and_fabricated_quote_rejected(self):
        for edits in [{"source_id": "note:someone-else"}, {"quote": "A fabricated promise"}]:
            item = dict(self.item, **edits)
            with self.assertRaises(app.Problem):
                app.validate_output("extract", {"items": [item], "complete": True, "warnings": []}, [{"id": "input", "text": self.text}])

    def test_bad_shapes_and_dates_rejected(self):
        for result in [[], {"items": "bad"}, {"items": [{"text": "Incomplete"}]}, {"items": [dict(self.item, due_date="2026-02-30")]}]:
            with self.assertRaises(app.Problem):
                app.validate_output("extract", result, [{"id": "input", "text": self.text}])

    def test_valid_output_is_not_claimed_semantically_verified(self):
        self.assertEqual(app.validate_output("extract", {"items": [self.item], "complete": True, "warnings": []}, [{"id": "input", "text": self.text}]), [self.item])

    def test_missing_key_is_explicit_unavailable(self):
        with patch.dict(app.os.environ, {}, clear=True), self.assertRaises(app.Problem) as e:
            app.call_llm("extract", [], self.date)
        self.assertEqual(e.exception.status, 503)

    def test_provider_quota_and_connection_failure(self):
        for failure, status in [(urllib.error.HTTPError("https://openrouter.ai/api",429,"quota",{},io.BytesIO()),429), (urllib.error.URLError("offline"),502)]:
            with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "unit-test-not-real"}), patch.object(app.urllib.request,"urlopen",side_effect=failure), self.assertRaises(app.Problem) as e:
                app.call_llm("extract", [], self.date)
            self.assertEqual(e.exception.status, status)

    def test_connection_diagnostics_classify_without_exposing_raw_errors(self):
        cases = [
            (ssl.SSLCertVerificationError("secret-detail"), "certificate"),
            (socket.gaierror("secret-detail"), "DNS"),
            (TimeoutError("secret-detail"), "35-second"),
            (ConnectionRefusedError("secret-detail"), "refused"),
            (ConnectionResetError("secret-detail"), "reset"),
            (ssl.SSLError("secret-detail"), "TLS"),
        ]
        for reason, expected in cases:
            with self.subTest(expected=expected):
                result = app.connection_error(urllib.error.URLError(reason))
                self.assertIn(expected, result)
                self.assertNotIn("secret-detail", result)
        self.assertNotIn("secret-detail", app.connection_error(urllib.error.URLError("secret-detail")))

    def test_provider_identifies_application_and_validates_response(self):
        envelope = {"choices": [{"message": {"content": json.dumps({"items": [self.item], "complete": True, "warnings": []})}}]}
        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "unit-test-not-real"}), patch.object(
            app.urllib.request, "urlopen", return_value=io.BytesIO(json.dumps(envelope).encode())
        ) as transport:
            result = app.call_llm("extract", [{"id": "input", "text": self.text}], self.date)
        request = transport.call_args.args[0]
        self.assertEqual(request.get_header("User-agent"), app.USER_AGENT)
        self.assertEqual(request.get_header("Accept"), "application/json")
        self.assertEqual(result["items"], [self.item])

    def test_invalid_contact_rejected_before_provider(self):
        with patch.object(app, "call_llm") as provider, self.assertRaises(app.Problem):
            app.mutate("/api/extract", {"contact_id": "missing", "text": self.text, "date": self.date})
        provider.assert_not_called()

    def test_reinitializing_does_not_duplicate_seed(self):
        app.initialize()
        self.assertEqual(len(app.state()["notes"]), 4)

    def test_alert_windows_reject_invalid_values(self):
        for value in [0, -1, "nonsense", 366]:
            with self.assertRaises(app.Problem):
                app.bounded_int(value, 14)


class SeedDateTests(unittest.TestCase):
    """Seed deadlines and note dates are offsets from the first-launch date, computed once and stored as plain dates."""
    PRIORITIES = {"northstar": 1, "harbor": 1, "cedar": 2, "orbit": 2, "maple": 2}

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous = app.DB

    def tearDown(self):
        app.DB = self.previous
        self.temp.cleanup()

    def launch(self, day, name="seed"):
        app.DB = Path(self.temp.name) / f"{name}.sqlite3"
        app.initialize(today=day)

    def snapshot(self):
        with app.connect() as db:
            return {
                "deadlines": {r["id"]: r["deadline"] for r in db.execute("SELECT id, deadline FROM companies")},
                "priorities": {r["id"]: r["priority"] for r in db.execute("SELECT id, priority FROM companies")},
                "contacts": [tuple(r) for r in db.execute("SELECT * FROM contacts ORDER BY id")],
                "notes": {r["id"]: (r["contact_id"], r["date"], r["text"]) for r in db.execute("SELECT * FROM notes")},
            }

    def flags(self, day):
        """Attention flags per company for a database viewed on `day`, using the app's own rule."""
        with app.connect() as db:
            out = {}
            for c in db.execute("SELECT * FROM companies"):
                dates = [r[0] for r in db.execute("SELECT n.date FROM notes n JOIN contacts k ON n.contact_id=k.id WHERE k.company_id=?", (c["id"],))]
                out[c["id"]] = app.attention(dict(c), dates, day)
        return out

    def test_deadlines_and_note_dates_are_offsets_from_the_reference_date(self):
        self.launch(dt.date(2026, 11, 29))
        snap = self.snapshot()
        self.assertEqual(snap["deadlines"], {"northstar": "2026-12-11", "harbor": "2026-12-06", "cedar": None, "orbit": "2026-12-03", "maple": None})
        self.assertEqual({k: v[1] for k, v in snap["notes"].items()},
                         {"maya-1": "2026-11-11", "maya-2": "2026-11-26", "eli-1": "2026-11-22", "samira-1": "2026-10-14"})

    def test_stored_values_are_ordinary_iso_dates(self):
        self.launch(dt.date(2026, 11, 29))
        for value in self.snapshot()["deadlines"].values():
            if value is not None:
                self.assertEqual(dt.date.fromisoformat(value).isoformat(), value)

    def test_a_fresh_database_on_any_date_has_companies_inside_the_default_window(self):
        # Includes a month boundary, a year boundary and a leap day.
        for day in [dt.date(2026, 11, 29), dt.date(2026, 12, 28), dt.date(2027, 3, 15), dt.date(2028, 2, 25), dt.date(2030, 6, 1)]:
            with self.subTest(day=day.isoformat()):
                self.launch(day, name=day.isoformat())
                flags = self.flags(day)
                self.assertIn("Application deadline in 7 days; no conversation saved yet", flags["harbor"])
                self.assertIn("Application deadline in 4 days; no conversation saved yet", flags["orbit"])

    def test_existing_database_is_not_rewritten_on_a_later_launch(self):
        self.launch(dt.date(2026, 11, 29))
        before = self.snapshot()
        app.initialize(today=dt.date(2027, 1, 1))
        self.assertEqual(self.snapshot(), before)

    def test_priorities_contacts_and_note_text_do_not_depend_on_the_date(self):
        self.launch(dt.date(2026, 11, 29), name="a")
        first = self.snapshot()
        self.launch(dt.date(2028, 2, 25), name="b")
        second = self.snapshot()
        self.assertEqual(first["priorities"], self.PRIORITIES)
        self.assertEqual(second["priorities"], self.PRIORITIES)
        self.assertEqual(first["contacts"], second["contacts"])
        self.assertEqual({k: (v[0], v[2]) for k, v in first["notes"].items()}, {k: (v[0], v[2]) for k, v in second["notes"].items()})


class SavedNoteMatchingTests(unittest.TestCase):
    """The server decides a note is 'already saved' by normalized() on clean_note_text(); the browser's normalizeNote() in static/app.js must give the
    same answers, or a note reported as already saved would not show the Suggest button (found during the #21 browser check).
    The same table is checked in tests/test_ui.cjs."""

    RULE = [("  Hello   World  ", "hello world"), ("A\r\nB", "a b"), ("a\x85b", "a b"), ("a\x1cb", "a b"), ("a\xa0b", "a b"),
            ("a" + chr(0x3000) + "b", "a b"), ("Stra" + chr(0xdf) + "e", "strasse"), ("a" + chr(0xfeff) + "b", "a" + chr(0xfeff) + "b"),
            ("TAB\tsep", "tab sep"), ("a" + chr(0x200b) + "b", "a" + chr(0x200b) + "b"), ("", ""),
            (chr(0xfeff) + "Hello", "hello"), (chr(0x200b) + " " + chr(0xfeff) + " Hello " + chr(0x200d), "hello"),
            ("hello" + chr(0xfeff), "hello"), (chr(0x200e) + chr(0x2060) + "A  B", "a b")]

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def test_the_normalization_table_shared_with_the_browser_test(self):
        for raw, expected in self.RULE:
            with self.subTest(raw=raw):
                self.assertEqual(app.normalized(app.clean_note_text(raw)), expected)

    def test_the_server_reports_a_spacing_variant_as_already_saved(self):
        text = "2026-11-03 Coffee chat\n\nWe met at the cafe. I will send the outline by Friday.\nShe will check."
        body = {"contact_id": "maya", "date": "2026-12-01"}
        first = app.mutate("/api/save-note", {**body, "text": text})
        self.assertFalse(first["reused"])
        for variant in (text.replace("cafe. ", "cafe.  "), text.replace("\n\n", "\n\n\n"), text.replace("\n", "\r\n"), "\n\n  " + text + "  \n\n", text.upper()):
            with self.subTest(variant=variant[:40]):
                again = app.mutate("/api/save-note", {**body, "text": variant})
                self.assertTrue(again["reused"])
                self.assertEqual(again["note_id"], first["note_id"])
        self.assertFalse(app.mutate("/api/save-note", {**body, "text": text.replace("Friday", "Monday")})["reused"])


if __name__ == "__main__":
    unittest.main()
