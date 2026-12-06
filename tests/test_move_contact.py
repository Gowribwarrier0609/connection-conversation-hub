"""Issue #47: moving a contact to another company keeps each past conversation credited to the company it happened at.

Local application tests, no AI. Samira is Cedar's only contact and has one old note (46 days ago), so Cedar's "more than 30
days ago" reminder is a clear signal that her past conversation is still credited to Cedar after she moves to Harbor
(priority 1, no notes, so "no conversation saved yet" is a clear signal for the new company).
"""
import datetime as dt
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app

STALE = "more than 30 days ago"
EMPTY = "no conversation saved yet"


class MoveContactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()

    def tearDown(self):
        app.DB = self.previous
        self.temp.cleanup()

    # ---- helpers
    def move(self, contact="samira", to="harbor", confirm=True, **extra):
        current = next(c for c in app.state()["contacts"] if c["id"] == contact)
        body = {"contact_id": contact, "name": current["name"], "role": current["role"], "context": current["context"],
                "company_id": to, **extra}
        if confirm:
            body["confirm_move"] = True
        return app.mutate("/api/contact/update", body)

    def reasons(self, company):
        return next(c for c in app.state()["companies"] if c["id"] == company)["reasons"]

    def company_of(self, note_id):
        return next(n for n in app.state()["notes"] if n["id"] == note_id)

    def rows(self):
        with app.connect() as db:
            return [tuple(r) for r in db.execute("SELECT note_id, company_id FROM note_company ORDER BY note_id")]

    def save_note(self, contact="samira", text="A new conversation after the move."):
        return app.mutate("/api/save-note", {"contact_id": contact, "date": dt.date.today().isoformat(), "text": text})

    def contact(self, contact_id="samira"):
        return next(c for c in app.state()["contacts"] if c["id"] == contact_id)

    # ---- the move needs confirmation
    def test_a_move_without_confirmation_changes_nothing_and_says_what_will_happen(self):
        out = self.move(confirm=False)
        self.assertFalse(out["updated"])
        self.assertEqual(out["needs_decision"], "move_company")
        self.assertEqual((out["from"]["id"], out["to"]["id"], out["notes"]), ("cedar", "harbor", 1))
        self.assertEqual(self.contact()["company_id"], "cedar")
        self.assertEqual(self.rows(), [])

    def test_the_confirmation_counts_only_conversation_notes(self):
        with app.connect() as db:
            db.execute("INSERT INTO notes VALUES('manual-1','samira','2026-11-01','Manual entry')")
            db.execute("INSERT INTO note_metadata VALUES('manual-1',0)")
        self.assertEqual(self.move(confirm=False)["notes"], 1)

    def test_a_confirmation_must_be_exactly_true(self):
        out = self.move(confirm=False, confirm_move="yes")
        self.assertEqual(out["needs_decision"], "move_company")
        self.assertEqual(self.contact()["company_id"], "cedar")

    # ---- the move itself
    def test_a_confirmed_move_changes_the_company_and_pins_past_notes_to_the_old_one(self):
        out = self.move()
        self.assertTrue(out["updated"] and out["moved"])
        self.assertEqual(out["pinned_notes"], 1)
        self.assertEqual(out["contact"]["company_id"], "harbor")
        self.assertEqual(self.rows(), [("samira-1", "cedar")])
        note = self.company_of("samira-1")
        self.assertEqual((note["company_id"], note["company_name"]), ("cedar", "Cedar Impact"))

    def test_the_old_company_keeps_the_conversation_and_the_new_company_starts_empty(self):
        self.assertTrue(any(STALE in r for r in self.reasons("cedar")))
        self.move()
        self.assertTrue(any(STALE in r for r in self.reasons("cedar")), "Cedar still shows Samira's old conversation")
        self.assertFalse(any(EMPTY in r for r in self.reasons("cedar")), "Cedar must not become 'no conversation saved yet'")
        self.assertTrue(any(EMPTY in r for r in self.reasons("harbor")), "Harbor has no conversation of its own yet")

    def test_a_new_note_after_the_move_credits_the_new_company(self):
        self.move()
        self.save_note()
        self.assertFalse(any(EMPTY in r for r in self.reasons("harbor")))
        self.assertTrue(any(STALE in r for r in self.reasons("cedar")), "Cedar's reminder is unchanged by the new note")
        newest = [n for n in app.state()["notes"] if n["contact_id"] == "samira" and n["id"] != "samira-1"][0]
        self.assertEqual(newest["company_id"], "harbor")

    def test_a_move_there_and_back_credits_each_note_to_the_company_it_was_saved_at(self):
        self.move("samira", "harbor")
        self.save_note(text="Saved while at Harbor.")
        self.move("samira", "cedar")
        notes = {n["id"]: n["company_id"] for n in app.state()["notes"] if n["contact_id"] == "samira"}
        saved_at_harbor = next(i for i in notes if i != "samira-1")
        self.assertEqual((notes["samira-1"], notes[saved_at_harbor]), ("cedar", "harbor"))
        self.assertFalse(any(EMPTY in r for r in self.reasons("harbor")), "Harbor keeps the conversation saved while she was there")
        self.assertTrue(any(STALE in r for r in self.reasons("cedar")), "Cedar's latest conversation is still the old one")

    def test_the_move_also_saves_name_role_and_context_edits(self):
        out = self.move(name="Samira Rao-Lee", role="Director", context="Moved teams.")
        self.assertEqual((out["contact"]["name"], out["contact"]["role"], out["contact"]["context"]),
                         ("Samira Rao-Lee", "Director", "Moved teams."))
        self.assertEqual(out["contact"]["company_id"], "harbor")

    def test_notes_that_are_not_conversations_are_pinned_too(self):
        with app.connect() as db:
            db.execute("INSERT INTO notes VALUES('manual-1','samira','2026-11-01','Manual entry')")
            db.execute("INSERT INTO note_metadata VALUES('manual-1',0)")
        self.assertEqual(self.move()["pinned_notes"], 2)
        self.assertEqual(self.rows(), [("manual-1", "cedar"), ("samira-1", "cedar")])

    # ---- actions and drafts are not changed
    def test_actions_and_drafts_are_not_changed_by_a_move(self):
        draft = app.mutate("/api/manual-draft", {"contact_id": "samira", "date": dt.date.today().isoformat(), "text": "Manual action entry (user created)."})
        row = {"index": None, "text": "Send Samira the outline", "company_id": "cedar", "target_contact_id": "samira", "target_name": "Samira Rao",
               "status": "open", "due_date": None, "selected": True}
        app.mutate("/api/approve", {"draft_id": draft["draft_id"], "items": [row]})
        app.mutate("/api/manual-draft", {"contact_id": "samira", "date": dt.date.today().isoformat(), "text": "Manual action entry (user created)."})
        before = (app.state()["actions"], app.state()["pending_drafts"])
        self.move()
        self.assertEqual((app.state()["actions"], app.state()["pending_drafts"]), before)
        self.assertEqual(app.state()["actions"][0]["company_id"], "cedar", "the action keeps the company it was tagged with")

    def test_a_draft_saved_before_the_move_asks_for_its_company_to_be_reviewed(self):
        # Documented behaviour, not a new rule: the target must belong to the action's company.
        draft = app.mutate("/api/manual-draft", {"contact_id": "samira", "date": dt.date.today().isoformat(), "text": "Manual action entry (user created)."})
        self.move()
        row = {"index": None, "text": "Send Samira the outline", "company_id": "cedar", "target_contact_id": "samira", "target_name": "Samira Rao",
               "status": "open", "due_date": None, "selected": True}
        with self.assertRaises(app.Problem) as caught:
            app.mutate("/api/approve", {"draft_id": draft["draft_id"], "items": [row]})
        self.assertIn("different company", str(caught.exception))
        row["company_id"] = "harbor"
        self.assertEqual(app.mutate("/api/approve", {"draft_id": draft["draft_id"], "items": [row]})["saved"], 1)

    def test_a_new_action_about_the_moved_contact_defaults_to_the_new_company(self):
        self.move()
        draft = app.mutate("/api/manual-draft", {"contact_id": "samira", "date": dt.date.today().isoformat(), "text": "Manual action entry (user created)."})
        row = {"index": None, "text": "Follow up with Samira", "target_contact_id": "samira", "target_name": "Samira Rao", "status": "open", "due_date": None, "selected": True}
        app.mutate("/api/approve", {"draft_id": draft["draft_id"], "items": [row]})
        self.assertEqual(app.state()["actions"][0]["company_id"], "harbor")

    # ---- refusals
    def test_the_same_company_is_ignored(self):
        out = self.move(to="cedar", confirm=False)
        self.assertTrue(out["updated"])
        self.assertFalse(out["moved"])
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.contact()["company_id"], "cedar")

    def test_an_unknown_company_is_rejected_and_nothing_changes(self):
        with self.assertRaises(app.Problem) as caught:
            self.move(to="nowhere")
        self.assertEqual(caught.exception.status, 400)
        self.assertEqual((self.contact()["company_id"], self.rows()), ("cedar", []))

    def test_a_list_or_object_id_is_a_clean_error_not_a_crash(self):
        for bad in (["samira"], {"a": 1}):
            with self.subTest(contact_id=bad):
                with self.assertRaises(app.Problem) as caught:
                    app.mutate("/api/contact/update", {"contact_id": bad, "name": "X"})
                self.assertEqual(caught.exception.status, 404)
            with self.subTest(company_id=bad):
                with self.assertRaises(app.Problem) as caught:
                    app.mutate("/api/company/update", {"company_id": bad, "name": "X", "priority": 2})
                self.assertEqual(caught.exception.status, 404)
        for bad in (["harbor"], {"a": 1}, 3):
            with self.subTest(target_company=bad):
                with self.assertRaises(app.Problem):
                    app.mutate("/api/contact/update", {"contact_id": "samira", "name": "Samira Rao", "company_id": bad})
        self.assertEqual((self.contact()["company_id"], self.rows()), ("cedar", []))

    def test_a_failed_move_pins_nothing(self):
        # The duplicate-name check runs before anything is written.
        with self.assertRaises(app.Problem) as caught:
            self.move(name="Eli Brooks")
        self.assertEqual(caught.exception.status, 409)
        self.assertEqual((self.contact()["company_id"], self.rows()), ("cedar", []))

    # ---- existing databases
    def test_a_database_without_the_table_behaves_as_before_and_gets_it_added(self):
        with app.connect() as db:
            db.execute("DROP TABLE note_company")
        app.initialize()
        self.assertEqual(self.rows(), [])
        for note in app.state()["notes"]:
            owner = next(c for c in app.state()["contacts"] if c["id"] == note["contact_id"])
            self.assertEqual(note["company_id"], owner["company_id"], "every note resolves to its contact's company")
        self.assertTrue(any(STALE in r for r in self.reasons("cedar")))

    def test_the_notes_table_itself_is_unchanged(self):
        with app.connect() as db:
            columns = [r[1] for r in db.execute("PRAGMA table_info(notes)")]
        self.assertEqual(columns, ["id", "contact_id", "date", "text"])


if __name__ == "__main__":
    unittest.main()
