"""Issue #21 review: the request-size limit must leave room for approving the 100 proposals a long note can produce.

Over a real local server on a temporary database; no AI. Before the limit was raised, an approval of 100 proposals with their
section fields (about 46 KB) was refused with HTTP 413.
"""
import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


class RequestSizeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous = app.DB
        app.DB = Path(self.temp.name) / "test.sqlite3"
        app.initialize()
        self.server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        connection.request("GET", "/api/state")
        self.token = json.loads(connection.getresponse().read())["token"]
        connection.close()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        app.DB = self.previous
        self.temp.cleanup()

    def post(self, path, payload):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        data = json.dumps(payload, ensure_ascii=False).encode()  # as a browser sends it: a four-byte character stays four bytes
        connection.request("POST", path, body=data, headers={"Content-Type": "application/json", "X-Local-Token": self.token})
        response = connection.getresponse()
        body = json.loads(response.read())
        connection.close()
        return response.status, body, len(data)

    def row(self, number):
        # About the size of a real sectioned proposal: long text, uncertainty note and the three section fields.
        return {"index": None, "text": f"Follow up with Maya Chen about item {number}: send the one-page outline and ask who signs off on the pilot report.",
                "company_id": "northstar", "target_contact_id": "maya", "target_name": "Maya Chen", "status": "open", "due_date": None, "selected": True,
                "actor": "user", "time_window": "by Friday", "uncertainty": "No exact day was agreed; confirm before relying on it.",
                "section": "2026-11-24 Follow-up call with Maya Chen (also in: 2026-11-30 Recap of open items)",
                "reference_date": "2026-11-24", "possible_duplicate_of": "Follow up with Maya Chen about the outline"}

    def test_approving_100_sectioned_proposals_is_accepted(self):
        status, draft, _ = self.post("/api/manual-draft", {"contact_id": "maya", "date": "2026-11-02", "text": "Manual action entry (user created)."})
        self.assertEqual(status, 200)
        rows = [self.row(n) for n in range(100)]
        status, body, size = self.post("/api/approve", {"draft_id": draft["draft_id"], "items": rows})
        self.assertGreater(size, 40000, "this request is the case the old limit refused")
        self.assertEqual((status, body.get("saved")), (200, 100))

    def test_a_request_far_over_the_limit_is_still_refused(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        connection.putrequest("POST", "/api/save-note")
        connection.putheader("Content-Type", "application/json")
        connection.putheader("X-Local-Token", self.token)
        connection.putheader("Content-Length", str(app.MAX_REQUEST_BYTES + 1))
        connection.endheaders()  # the declared size alone is refused; no body is sent
        self.assertEqual(connection.getresponse().status, 413)
        connection.close()

    def test_a_note_of_12000_four_byte_characters_is_accepted(self):
        status, body, size = self.post("/api/save-note", {"contact_id": "maya", "date": "2026-11-02", "text": "\U0001F600" * 12000})
        self.assertGreater(size, 40000)
        self.assertEqual(status, 200)

    def test_the_limit_is_a_named_constant_above_the_largest_documented_case(self):
        self.assertGreaterEqual(app.MAX_REQUEST_BYTES, 4 * 12000 + 8192)


if __name__ == "__main__":
    unittest.main()
