"""Issue #45: one retry for a timeout or transient network error, a configurable timeout and an overall time budget.
Provider fixtures and mocked network failures, not live AI; the forced-timeout live experiment is in docs/evaluation.md."""
import io
import json
from pathlib import Path
import socket
import ssl
import sys
import unittest
import urllib.error
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app
from test_llm_settings import NOTE, SOURCES, payloads, reply


def run(replies, **settings):
    """Run call_llm with mocked transport. settings are module attributes to patch (AI_TIMEOUT, TOTAL_BUDGET, ...)."""
    patches = [patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}),
               patch.object(app.urllib.request, "urlopen", side_effect=replies),
               patch.object(app.time, "sleep")]
    patches += [patch.object(app, name, value) for name, value in settings.items()]
    entered = [p.start() for p in patches]
    try:
        try:
            return app.call_llm("extract", SOURCES, "2026-11-02"), entered[1], entered[2], None
        except app.Problem as caught:
            return None, entered[1], entered[2], caught
    finally:
        for p in patches:
            p.stop()


def dns():
    return urllib.error.URLError(socket.gaierror(8, "secret-host-detail"))


class RetryOnTransientErrors(unittest.TestCase):
    def test_a_timeout_is_retried_once_and_recovers(self):
        result, transport, sleep, caught = run([TimeoutError("secret-detail"), reply()])
        self.assertIsNone(caught)
        self.assertEqual(transport.call_count, 2)
        self.assertEqual(result["diagnostics"]["network_retry"], "timeout")
        self.assertEqual(result["diagnostics"]["calls"], 2)
        sleep.assert_not_called()

    def test_a_dns_failure_waits_one_second_then_retries(self):
        result, transport, sleep, caught = run([dns(), reply()])
        self.assertIsNone(caught)
        self.assertEqual(transport.call_count, 2)
        self.assertEqual(result["diagnostics"]["network_retry"], "dns")
        sleep.assert_called_once_with(app.NETWORK_RETRY_PAUSE)

    def test_connection_reset_and_tls_hiccups_are_retried(self):
        for error, label in ((ConnectionResetError("x"), "reset"), (urllib.error.URLError(ssl.SSLError("x")), "tls"),
                             (urllib.error.URLError(TimeoutError("x")), "timeout")):
            with self.subTest(label):
                result, transport, _, caught = run([error, reply()])
                self.assertIsNone(caught)
                self.assertEqual((transport.call_count, result["diagnostics"]["network_retry"]), (2, label))

    def test_two_failures_show_the_existing_message_and_stop_after_two_calls(self):
        _, transport, _, caught = run([TimeoutError("secret-detail"), TimeoutError("secret-detail")])
        self.assertEqual(transport.call_count, 2)
        self.assertIn("35-second", str(caught))
        self.assertIn("Nothing was saved", str(caught))
        self.assertNotIn("secret-detail", str(caught))
        self.assertEqual(caught.diagnostics["network_retry"], "timeout")
        self.assertEqual(caught.diagnostics["calls"], 2)

    def test_failures_that_will_not_get_better_are_not_retried(self):
        errors = [urllib.error.URLError(ssl.SSLCertVerificationError("x")), ConnectionRefusedError("x"),
                  urllib.error.URLError("some other reason")]
        for error in errors:
            with self.subTest(type(error).__name__):
                _, transport, _, caught = run([error, reply()])
                self.assertEqual(transport.call_count, 1)
                self.assertIsNotNone(caught)

    def test_http_errors_are_never_retried(self):
        for code in (400, 401, 402, 403, 429, 500, 502):
            with self.subTest(code):
                error = urllib.error.HTTPError("https://x", code, "x", {}, io.BytesIO(b"{}"))
                _, transport, _, caught = run([error, reply()])
                self.assertEqual(transport.call_count, 1)
                self.assertIsNotNone(caught)

    def test_the_connection_error_message_names_the_timeout_that_applied(self):
        _, transport, _, caught = run([TimeoutError("x"), TimeoutError("x")], AI_TIMEOUT=7.0, RETRY_TIMEOUT=35.0)
        self.assertEqual(transport.call_count, 2)
        self.assertIn("35-second", str(caught))  # the retry, which failed last, had 35 seconds
        _, transport, _, caught = run([TimeoutError("x"), reply()], AI_TIMEOUT=7.0, RETRY_TIMEOUT=35.0, TOTAL_BUDGET=20.0)
        self.assertEqual(transport.call_count, 1)  # a 35 second retry does not fit in 20 seconds
        self.assertIn("7-second", str(caught))


class RetryPayloadAndTimeout(unittest.TestCase):
    def test_the_first_attempt_is_identical_to_a_run_without_failures(self):
        _, plain, _, _ = run([reply()])
        _, retried, _, _ = run([TimeoutError("x"), reply()])
        self.assertEqual(payloads(plain)[0], payloads(retried)[0])

    def test_by_default_the_retry_uses_the_same_settings(self):
        _, transport, _, _ = run([TimeoutError("x"), reply()])
        first, second = payloads(transport)
        self.assertEqual(first, second)

    def test_a_retry_effort_changes_only_the_retry(self):
        _, transport, _, _ = run([TimeoutError("x"), reply()], NETWORK_RETRY_EFFORT="low")
        first, second = payloads(transport)
        self.assertNotIn("reasoning", first)
        self.assertEqual(second["reasoning"], {"effort": "low"})
        self.assertEqual({k: v for k, v in second.items() if k != "reasoning"}, first)

    def test_the_configured_timeout_reaches_the_request_and_the_retry_gets_at_least_the_default(self):
        _, transport, _, _ = run([reply()], AI_TIMEOUT=7.0)
        self.assertEqual(transport.call_args.kwargs["timeout"], 7.0)
        _, transport, _, _ = run([TimeoutError("x"), reply()], AI_TIMEOUT=7.0, RETRY_TIMEOUT=35.0)
        self.assertEqual([c.kwargs["timeout"] for c in transport.call_args_list], [7.0, 35.0])

    def test_retry_timeout_is_never_below_the_default(self):
        self.assertEqual(app.RETRY_TIMEOUT, max(app.AI_TIMEOUT, 35.0))

    def test_parse_timeout(self):
        cases = {None: 35.0, "": 35.0, "abc": 35.0, "nan": 35.0, "20": 20.0, " 12.5 ": 12.5, "1": 2.0, "-5": 2.0, "500": 120.0}
        for value, expected in cases.items():
            with self.subTest(value):
                self.assertEqual(app.parse_timeout(value), expected)

    def test_diagnostics_never_contain_the_note(self):
        result, _, _, _ = run([TimeoutError("x"), reply()])
        self.assertNotIn("SECRET-NOTE-MARKER", json.dumps(result["diagnostics"]))


class OverallBudget(unittest.TestCase):
    def test_no_retry_starts_when_it_could_not_finish_inside_the_budget(self):
        _, transport, _, caught = run([TimeoutError("x"), reply()], TOTAL_BUDGET=34.0)
        self.assertEqual(transport.call_count, 1)
        self.assertIn("35-second", str(caught))

    def test_a_cut_off_reply_is_not_retried_over_budget(self):
        _, transport, _, caught = run([reply(finish="length"), reply()], TOTAL_BUDGET=34.0)
        self.assertEqual(transport.call_count, 1)
        self.assertIn("truncated", str(caught))

    def test_a_validation_retry_is_not_made_over_budget(self):
        bad = {"items": [{"text": "x"}], "complete": True, "warnings": []}
        _, transport, _, caught = run([reply(bad), reply()], TOTAL_BUDGET=34.0)
        self.assertEqual(transport.call_count, 1)
        self.assertIsNotNone(caught)

    def test_a_schema_rejection_is_not_retried_over_budget(self):
        body = json.dumps({"error": {"code": "json_schema_failed", "message": "json schema"}}).encode()
        error = urllib.error.HTTPError("https://x", 400, "x", {}, io.BytesIO(body))
        _, transport, _, caught = run([error, reply()], TOTAL_BUDGET=34.0)
        self.assertEqual(transport.call_count, 1)
        self.assertIsNotNone(caught)

    def test_retries_still_work_together_inside_the_budget_and_stay_capped(self):
        result, transport, _, _ = run([TimeoutError("x"), reply(finish="length"), reply()])
        self.assertEqual(transport.call_count, 3)
        self.assertTrue(result["diagnostics"]["network_retry"] and result["diagnostics"]["truncation_retry"])
        _, transport, _, caught = run([TimeoutError("x"), reply(finish="length"), reply(finish="length"), reply()])
        self.assertEqual(transport.call_count, 3)
        self.assertIn("truncated", str(caught))
        _, transport, _, caught = run([TimeoutError("x"), TimeoutError("x"), reply()])
        self.assertEqual(transport.call_count, 2)


if __name__ == "__main__":
    unittest.main()
