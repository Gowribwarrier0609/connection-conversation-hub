"""Issue #45: one retry for a fast network failure (DNS, connection reset, TLS hiccup); a timeout is NOT retried.
Provider fixtures and mocked network failures, not live AI. Why a timeout is not retried: docs/evaluation.md (#45)."""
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
    """Run call_llm with mocked transport. settings are module attributes to patch (for example AI_TIMEOUT)."""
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


class FastNetworkFailuresAreRetriedOnce(unittest.TestCase):
    def test_a_dns_failure_waits_one_second_then_retries(self):
        result, transport, sleep, caught = run([dns(), reply()])
        self.assertIsNone(caught)
        self.assertEqual(transport.call_count, 2)
        self.assertEqual(result["diagnostics"]["network_retry"], "dns")
        self.assertEqual(result["diagnostics"]["calls"], 2)
        sleep.assert_called_once_with(app.NETWORK_RETRY_PAUSE)

    def test_connection_reset_and_tls_hiccups_are_retried_without_a_pause(self):
        for error, label in ((ConnectionResetError("x"), "reset"), (urllib.error.URLError(ConnectionResetError("x")), "reset"),
                             (urllib.error.URLError(ssl.SSLError("x")), "tls"), (ssl.SSLError("x"), "tls")):
            with self.subTest(label, error=type(error).__name__):
                result, transport, sleep, caught = run([error, reply()])
                self.assertIsNone(caught)
                self.assertEqual((transport.call_count, result["diagnostics"]["network_retry"]), (2, label))
                sleep.assert_not_called()

    def test_two_failures_show_the_existing_message_after_exactly_two_calls(self):
        _, transport, _, caught = run([dns(), dns(), reply()])
        self.assertEqual(transport.call_count, 2)
        self.assertIn("DNS lookup failed", str(caught))
        self.assertIn("Nothing was saved", str(caught))
        self.assertNotIn("secret-host-detail", str(caught))
        self.assertEqual(caught.diagnostics["network_retry"], "dns")
        self.assertEqual(caught.diagnostics["calls"], 2)

    def test_the_retry_asks_exactly_the_same_question(self):
        _, transport, _, _ = run([dns(), reply()])
        first, second = payloads(transport)
        self.assertEqual(first, second)

    def test_the_first_attempt_is_identical_to_a_run_without_failures(self):
        _, plain, _, _ = run([reply()])
        _, retried, _, _ = run([dns(), reply()])
        self.assertEqual(payloads(plain)[0], payloads(retried)[0])

    def test_a_retry_can_be_followed_by_the_truncation_retry_but_nothing_more(self):
        result, transport, _, _ = run([dns(), reply(finish="length"), reply()])
        self.assertEqual(transport.call_count, 3)
        self.assertTrue(result["diagnostics"]["network_retry"] and result["diagnostics"]["truncation_retry"])
        _, transport, _, caught = run([dns(), reply(finish="length"), reply(finish="length"), reply()])
        self.assertEqual(transport.call_count, 3)
        self.assertIn("truncated", str(caught))


class OtherFailuresAreNotRetried(unittest.TestCase):
    def test_a_timeout_is_not_retried(self):
        # In the #45 forced-timeout run every real hang hung again on the retry, doubling the wait; see docs/evaluation.md.
        for error in (TimeoutError("secret-detail"), urllib.error.URLError(TimeoutError("secret-detail")),
                      urllib.error.URLError(socket.timeout("secret-detail"))):
            with self.subTest(type(error).__name__):
                _, transport, sleep, caught = run([error, reply()])
                self.assertEqual(transport.call_count, 1)
                self.assertIn("35-second", str(caught))
                self.assertNotIn("secret-detail", str(caught))
                self.assertEqual(caught.diagnostics["network_retry"], "")
                sleep.assert_not_called()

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


class TimeoutSettingAndDiagnostics(unittest.TestCase):
    def test_parse_timeout(self):
        cases = {None: 35.0, "": 35.0, "abc": 35.0, "nan": 35.0, "20": 20.0, " 12.5 ": 12.5, "1": 2.0, "-5": 2.0, "500": 120.0}
        for value, expected in cases.items():
            with self.subTest(value):
                self.assertEqual(app.parse_timeout(value), expected)

    def test_the_default_is_35_seconds_and_the_configured_value_reaches_the_request(self):
        self.assertEqual(app.AI_TIMEOUT, 35.0)
        _, transport, _, _ = run([reply()])
        self.assertEqual(transport.call_args.kwargs["timeout"], 35.0)
        _, transport, _, _ = run([reply()], AI_TIMEOUT=90.0)
        self.assertEqual(transport.call_args.kwargs["timeout"], 90.0)

    def test_the_error_message_names_the_configured_timeout(self):
        _, _, _, caught = run([TimeoutError("x")], AI_TIMEOUT=90.0)
        self.assertIn("90-second", str(caught))

    def test_diagnostics_carry_a_start_time_but_never_the_note(self):
        result, _, _, _ = run([reply()])
        pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"
        self.assertRegex(result["diagnostics"]["started_at"], pattern)
        _, _, _, caught = run([TimeoutError("x")])
        self.assertRegex(caught.diagnostics["started_at"], pattern)
        for diagnostics in (result["diagnostics"], caught.diagnostics):
            self.assertNotIn("SECRET-NOTE-MARKER", json.dumps(diagnostics))


if __name__ == "__main__":
    unittest.main()
