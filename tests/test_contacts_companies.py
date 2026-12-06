"""Issue #38: add and edit contacts and companies. Local application tests, no AI."""
import datetime as dt
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


class PeopleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()

    def tearDown(self):
        app.DB = self.previous
        self.temp.cleanup()

    def add_contact(self, **extra):
        return app.mutate("/api/contact/create", {"name": "Jordan Lee", "company_id": "northstar", "role": "Recruiter", "context": "Met at a fair.", **extra})

    def add_company(self, **extra):
        return app.mutate("/api/company/create", {"name": "Birch Labs", "priority": 2, "deadline": None, "context": "Fictional.", **extra})

    def snapshot(self):
        state = app.state()
        return state["notes"], state["actions"], state["pending_drafts"]

    # ---- contacts
    def test_add_contact_appears_in_state_and_can_receive_a_note(self):
        out = self.add_contact()
        self.assertTrue(out["created"])
        contact = out["contact"]
        self.assertEqual((contact["name"], contact["company_id"], contact["role"]), ("Jordan Lee", "northstar", "Recruiter"))
        self.assertTrue(contact["id"].startswith("user-"))
        self.assertIn(contact["id"], [c["id"] for c in app.state()["contacts"]])
        saved = app.mutate("/api/save-note", {"contact_id": contact["id"], "date": dt.date.today().isoformat(), "text": "We met."})
        self.assertFalse(saved["reused"])

    def test_contact_validation(self):
        bad = [{"name": ""}, {"name": "   "}, {"name": 5}, {"name": "x" * 201}, {"role": "x" * 201}, {"role": 5},
               {"context": "x" * 2001}, {"company_id": "nope"}, {"company_id": None}, {"company_id": 7}]
        for change in bad:
            with self.subTest(change=str(change)[:40]), self.assertRaises(app.Problem):
                self.add_contact(**change)
        self.assertEqual(len(app.state()["contacts"]), 3)  # nothing was created

    def test_exact_duplicate_name_asks_instead_of_rejecting_or_creating(self):
        out = self.add_contact(name="  maya   CHEN ", company_id="harbor")
        self.assertFalse(out["created"])
        self.assertEqual(out["needs_decision"], "duplicate_name")
        found = out["existing"][0]
        self.assertEqual((found["id"], found["name"], found["company_name"]), ("maya", "Maya Chen", "Northstar Labs"))
        self.assertEqual(len(app.state()["contacts"]), 3)

    def test_confirming_a_different_person_still_needs_a_qualifier(self):
        with self.assertRaises(app.Problem) as caught:
            self.add_contact(name="Maya Chen", company_id="harbor", confirm_new=True)
        self.assertEqual(caught.exception.status, 409)
        self.assertIn("Add a detail", str(caught.exception))
        self.assertEqual(len(app.state()["contacts"]), 3)

    def test_a_qualified_name_is_saved(self):
        out = self.add_contact(name="Maya Chen (Harbor Analytics)", company_id="harbor", confirm_new=True)
        self.assertTrue(out["created"])
        self.assertEqual(len(app.state()["contacts"]), 4)

    def test_confirm_new_must_be_exactly_true(self):
        for value in ("true", 1, "yes"):
            out = self.add_contact(name="Maya Chen", confirm_new=value)
            self.assertEqual(out["needs_decision"], "duplicate_name")

    def test_same_first_name_in_other_companies_is_not_a_duplicate(self):
        self.assertTrue(self.add_contact(name="Eli", company_id="orbit")["created"])  # "Eli Brooks" exists elsewhere; only an exact match asks

    def test_update_contact_changes_only_that_contact(self):
        before = self.snapshot()
        out = app.mutate("/api/contact/update", {"contact_id": "maya", "name": "Maya Chen-Lee", "role": "Director", "context": "New context."})
        self.assertEqual((out["contact"]["name"], out["contact"]["role"], out["contact"]["company_id"]), ("Maya Chen-Lee", "Director", "northstar"))
        self.assertEqual(self.snapshot(), before)  # notes, actions and drafts untouched
        self.assertEqual(next(c for c in app.state()["contacts"] if c["id"] == "eli")["name"], "Eli Brooks")

    def test_update_keeping_the_same_name_is_fine(self):
        out = app.mutate("/api/contact/update", {"contact_id": "maya", "name": "maya chen", "role": "", "context": ""})
        self.assertTrue(out["updated"])

    def test_renaming_to_another_contacts_exact_name_is_refused(self):
        with self.assertRaises(app.Problem) as caught:
            app.mutate("/api/contact/update", {"contact_id": "maya", "name": "Eli Brooks"})
        self.assertEqual(caught.exception.status, 409)
        self.assertEqual(next(c for c in app.state()["contacts"] if c["id"] == "maya")["name"], "Maya Chen")

    def test_changing_a_contacts_company_is_not_available_yet(self):
        with self.assertRaises(app.Problem):
            app.mutate("/api/contact/update", {"contact_id": "maya", "name": "Maya Chen", "company_id": "harbor"})
        same = app.mutate("/api/contact/update", {"contact_id": "maya", "name": "Maya Chen", "company_id": "northstar"})
        self.assertTrue(same["updated"])

    def test_update_unknown_contact_is_not_found(self):
        with self.assertRaises(app.Problem) as caught:
            app.mutate("/api/contact/update", {"contact_id": "nope", "name": "X"})
        self.assertEqual(caught.exception.status, 404)

    # ---- companies
    def test_add_company_appears_in_state_with_reminders_computed(self):
        out = self.add_company(priority=1)
        company = out["company"]
        self.assertEqual((company["name"], company["priority"], company["deadline"]), ("Birch Labs", 1, None))
        shown = next(c for c in app.state()["companies"] if c["id"] == company["id"])
        self.assertTrue(any("priority is 1" in r for r in shown["reasons"]))

    def test_company_validation(self):
        bad = [{"name": ""}, {"name": "x" * 201}, {"priority": 0}, {"priority": 4}, {"priority": True}, {"priority": "1"},
               {"priority": None}, {"priority": 1.5}, {"deadline": "2026-13-40"}, {"deadline": "next week"}, {"deadline": 5},
               {"context": "x" * 2001}]
        for change in bad:
            with self.subTest(change=str(change)[:40]), self.assertRaises(app.Problem):
                self.add_company(**change)
        self.assertEqual(len(app.state()["companies"]), 5)

    def test_empty_deadline_means_none_and_a_past_deadline_is_allowed(self):
        self.assertIsNone(self.add_company(deadline="")["company"]["deadline"])
        past = self.add_company(name="Old Co", deadline="2020-01-01")["company"]
        shown = next(c for c in app.state()["companies"] if c["id"] == past["id"])
        self.assertEqual(shown["deadline"], "2020-01-01")
        self.assertFalse(any("deadline" in r.lower() for r in shown["reasons"]))  # a past date gives no reminder

    def test_duplicate_company_name_asks_then_needs_a_qualifier(self):
        out = self.add_company(name="northstar  labs")
        self.assertEqual((out["created"], out["needs_decision"], out["kind"]), (False, "duplicate_name", "company"))
        with self.assertRaises(app.Problem):
            self.add_company(name="Northstar Labs", confirm_new=True)
        self.assertTrue(self.add_company(name="Northstar Labs (West)", confirm_new=True)["created"])

    def test_priority_and_deadline_edits_change_the_reminders(self):
        company = self.add_company(priority=3)["company"]
        reasons = lambda: next(c for c in app.state()["companies"] if c["id"] == company["id"])["reasons"]
        self.assertEqual(reasons(), [])
        app.mutate("/api/company/update", {"company_id": company["id"], "name": "Birch Labs", "priority": 1, "deadline": None, "context": ""})
        self.assertTrue(any("priority is 1" in r for r in reasons()))
        soon = (dt.date.today() + dt.timedelta(days=5)).isoformat()
        app.mutate("/api/company/update", {"company_id": company["id"], "name": "Birch Labs", "priority": 2, "deadline": soon, "context": ""})
        self.assertTrue(any("deadline in 5 days" in r.lower() for r in reasons()))
        app.mutate("/api/company/update", {"company_id": company["id"], "name": "Birch Labs", "priority": 2, "deadline": "", "context": ""})
        self.assertEqual(reasons(), [])

    def test_company_update_leaves_notes_actions_and_contacts_alone(self):
        before = (self.snapshot(), app.state()["contacts"])
        app.mutate("/api/company/update", {"company_id": "northstar", "name": "Northstar Labs International", "priority": 2, "deadline": None, "context": "Edited."})
        self.assertEqual((self.snapshot(), app.state()["contacts"]), before)
        self.assertEqual(next(c for c in app.state()["companies"] if c["id"] == "northstar")["priority"], 2)

    def test_company_rename_to_another_exact_name_is_refused_and_unknown_company_not_found(self):
        with self.assertRaises(app.Problem) as caught:
            app.mutate("/api/company/update", {"company_id": "orbit", "name": "Harbor Analytics", "priority": 2})
        self.assertEqual(caught.exception.status, 409)
        with self.assertRaises(app.Problem) as caught:
            app.mutate("/api/company/update", {"company_id": "nope", "name": "X", "priority": 1})
        self.assertEqual(caught.exception.status, 404)

    def test_new_company_and_contact_can_be_used_together(self):
        company = self.add_company()["company"]
        contact = self.add_contact(name="Sam Ito", company_id=company["id"])["contact"]
        self.assertEqual(contact["company_id"], company["id"])


if __name__ == "__main__":
    unittest.main()
