"""Issue #19: evaluate_extraction.py can run two servers (for example the 20b and the 120b) in one process, request by request.

Offline: the "servers" are tiny local stand-ins on spare ports that return the labelled items; no AI, no key, no quota.
"""
import contextlib
import io
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import compare_runs as cr
import evaluate_extraction as ev

IDS = ("explicit", "no-action")
LOG = []
LOCK = threading.Lock()


def make_server(name, model, fail_on=(), ready=True):
    """A stand-in for the app: /api/extract answers with the labelled items. fail_on lists extract request numbers (from 1) that return 502."""
    cases = {c["text"]: c for c in ev.load_set(str(ev.SET_PATH), "all")}
    counter = {"extracts": 0}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self.reply(200, {"ai_ready": ready, "token": "t-" + name, "model": model, "prompt_version": "current"})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/extract":
                with LOCK:
                    counter["extracts"] += 1
                    number = counter["extracts"]
                    LOG.append((name, body["text"]))
                if number in fail_on:
                    return self.reply(502, {"error": "The AI answer was cut off.", "diagnostics": {"finish_reason": "length"}})
                self.reply(200, {"draft_id": "d", "items": ev.perfect_items(cases[body["text"]]), "model": model, "response_mode": "schema",
                                 "diagnostics": {"finish_reason": "stop", "cost": 0.001, "provider": "P"}})
            else:
                self.reply(200, {})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


class Base(unittest.TestCase):
    def setUp(self):
        LOG.clear()
        self.cases = [c for c in ev.load_set(str(ev.SET_PATH), "all") if c["id"] in IDS]
        self.servers = []
        self.temp = tempfile.TemporaryDirectory()
        (Path(self.temp.name) / "data").mkdir()
        self.root = patch.object(ev, "ROOT", Path(self.temp.name))
        self.root.start()

    def tearDown(self):
        self.root.stop()
        for server in self.servers:
            server.shutdown()
            server.server_close()
        self.temp.cleanup()

    def start(self, name, model, **kwargs):
        server, port = make_server(name, model, **kwargs)
        self.servers.append(server)
        return port

    def run_main(self, *argv):
        out = io.StringIO()
        with patch.object(sys, "argv", ["evaluate_extraction.py", "--ids", ",".join(IDS), "--pause", "0", *argv]), contextlib.redirect_stdout(out):
            try:
                ev.main()
            except SystemExit as stopped:
                return out.getvalue(), stopped
        return out.getvalue(), None

    def files(self):
        return sorted((Path(self.temp.name) / "data").glob("extraction_eval_results_*.json"))


class AlternationTests(Base):
    def test_both_servers_get_every_note_every_run_and_the_first_one_swaps(self):
        a, b = self.start("a", "model-20b"), self.start("b", "model-120b")
        ev.run_live_many(self.cases, [("20b", a), ("120b", b)], 2, 0)
        order = [name for name, _ in LOG]
        self.assertEqual(order, ["a", "b", "b", "a", "a", "b", "b", "a"], "per note and run: both servers, the first to go swaps each time")
        for case in self.cases:
            self.assertEqual(sorted(n for n, text in LOG if text == case["text"]), ["a", "a", "b", "b"], "same note, two runs, both servers")

    def test_the_two_servers_are_never_run_at_the_same_time(self):
        a, b = self.start("a", "m1"), self.start("b", "m2")
        ev.run_live_many(self.cases[:1], [("x", a), ("y", b)], 3, 0)
        self.assertEqual(len(LOG), 6)

    def test_a_server_that_is_not_ready_stops_the_run_before_any_extraction(self):
        a, b = self.start("a", "m1"), self.start("b", "m2", ready=False)
        with self.assertRaises(SystemExit) as stopped:
            ev.run_live_many(self.cases, [("x", a), ("y", b)], 1, 0)
        self.assertIn("port " + str(b), str(stopped.exception))
        self.assertEqual(LOG, [])

    def test_an_error_on_one_server_is_recorded_for_that_server_only(self):
        a, b = self.start("a", "m1"), self.start("b", "m2", fail_on=(1,))
        out = ev.run_live_many(self.cases[:1], [("x", a), ("y", b)], 2, 0)
        runs_x, runs_y = out["x"][0][self.cases[0]["id"]], out["y"][0][self.cases[0]["id"]]
        self.assertEqual(([("items" in r) for r in runs_x], [("items" in r) for r in runs_y]), ([True, True], [False, True]))
        self.assertEqual(runs_y[0]["error"], 502)

    def test_one_port_still_works_as_before(self):
        a = self.start("a", "m1")
        recorded, model, prompt = ev.run_live(self.cases, a, 2, 0)
        self.assertEqual((model, prompt, len(LOG)), ("m1", "current", 4))
        self.assertEqual({k: len(v) for k, v in recorded.items()}, {c["id"]: 2 for c in self.cases})


class FilesTests(Base):
    def test_each_server_gets_its_own_results_file_with_its_own_model_and_label(self):
        a, b = self.start("a", "openai/gpt-oss-20b"), self.start("b", "openai/gpt-oss-120b", fail_on=(1,))
        text, stopped = self.run_main("--ports", f"{a},{b}", "--labels", "20b,120b", "--runs", "2", "--split", "all")
        self.assertIsNone(stopped, text)
        files = self.files()
        self.assertEqual(len(files), 2)
        by_label = {json.loads(f.read_text(encoding="utf-8"))["label"]: json.loads(f.read_text(encoding="utf-8")) for f in files}
        self.assertEqual(sorted(by_label), ["120b", "20b"])
        self.assertEqual((by_label["20b"]["model"], by_label["20b"]["port"], by_label["20b"]["alternating_with"]), ("openai/gpt-oss-20b", a, ["120b"]))
        self.assertEqual((by_label["120b"]["model"], by_label["120b"]["port"]), ("openai/gpt-oss-120b", b))
        self.assertEqual((by_label["20b"]["errors"], by_label["120b"]["errors"]), (0, 1))
        self.assertEqual(by_label["20b"]["summary"]["runs"], 4)
        self.assertEqual(by_label["120b"]["summary"]["runs"], 3, "the failed request is not scored but is counted as an error")
        self.assertTrue(all(f.name.endswith(("_20b.json", "_120b.json")) for f in files))
        self.assertNotIn(str(ROOT / "data"), [str(f.parent) for f in files], "the test never writes into the real data folder")

    def test_compare_runs_reads_both_files(self):
        a, b = self.start("a", "openai/gpt-oss-20b"), self.start("b", "openai/gpt-oss-120b")
        self.run_main("--ports", f"{a},{b}", "--labels", "20b,120b", "--runs", "1", "--split", "all")
        summaries = [cr.summarize(cr.load(str(f)), {"explicit": "development", "no-action": "development"}) for f in self.files()]
        self.assertEqual(sorted((s["label"], s["model"]) for s in summaries), [("120b", "openai/gpt-oss-120b"), ("20b", "openai/gpt-oss-20b")])
        for s in summaries:
            self.assertEqual((s["requests"], s["errors"], s["prompt_version"]), (2, 0, "current"))
            self.assertEqual(s["splits"]["development"], {"runs": 2, "perfect": 2})
        self.assertIn("120b | openai/gpt-oss-120b", cr.table(summaries, False))

    def test_a_single_port_run_writes_one_file_named_as_before(self):
        a = self.start("a", "m1")
        self.run_main("--port", str(a), "--runs", "1", "--label", "control", "--split", "all")
        files = self.files()
        self.assertEqual(len(files), 1)
        self.assertNotIn("_control", files[0].name)
        self.assertEqual(json.loads(files[0].read_text(encoding="utf-8"))["label"], "control")

    def test_the_self_check_still_saves_nothing(self):
        text, stopped = self.run_main("--self-check", "--split", "all")
        self.assertIsNone(stopped)
        self.assertEqual(self.files(), [])
        self.assertIn('"errors": 0', text)


class ArgumentTests(Base):
    def stops_with(self, *argv):
        text, stopped = self.run_main(*argv)
        self.assertIsNotNone(stopped, text)
        self.assertEqual(LOG, [])
        self.assertEqual(self.files(), [])
        return str(stopped)

    def test_ports_need_one_label_each(self):
        self.assertIn("one label per port", self.stops_with("--ports", "8781,8782"))
        self.assertIn("one label per port", self.stops_with("--ports", "8781,8782", "--labels", "20b"))

    def test_labels_must_differ_and_be_safe_file_names(self):
        self.assertIn("different from each other", self.stops_with("--ports", "8781,8782", "--labels", "x,x"))
        self.assertIn("different from each other", self.stops_with("--ports", "8781,8782", "--labels", "a/b,c"))

    def test_ports_must_be_numbers_and_different_and_at_least_two(self):
        self.assertIn("port numbers", self.stops_with("--ports", "8781,abc", "--labels", "a,b"))
        self.assertIn("twice", self.stops_with("--ports", "8781,8781", "--labels", "a,b"))
        self.assertIn("at least two", self.stops_with("--ports", "8781", "--labels", "a"))

    def test_ports_is_not_combined_with_the_offline_modes_or_the_single_label(self):
        for extra in ("--self-check", "--label=x"):
            self.assertIn("live run", self.stops_with("--ports", "8781,8782", "--labels", "a,b", extra))

    def test_parse_targets_pairs_labels_with_ports_in_order(self):
        self.assertEqual(ev.parse_targets("8781, 8782", "20b, 120b"), [("20b", 8781), ("120b", 8782)])


if __name__ == "__main__":
    unittest.main()
