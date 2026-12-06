"""Issue #30: request settings, truncation retry and request diagnostics. Provider fixtures, not live AI."""
import io
import json
from pathlib import Path
import sys
import unittest
import urllib.error
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app

NOTE = "I will send Maya the revised outline. SECRET-NOTE-MARKER"
ITEM = {"text": "Send Maya the outline", "due_date": None, "uncertainty": "", "source_id": "input",
        "quote": "I will send Maya the revised outline.", "category": "next_action", "target_name": "Maya"}
GOOD = {"items": [ITEM], "complete": True, "warnings": []}
SOURCES = [{"id": "input", "text": NOTE}]


def reply(content=None, finish="stop", usage=None, provider=None):
    envelope = {"choices": [{"finish_reason": finish, "message": {"content": json.dumps(GOOD if content is None else content)}}]}
    if usage is not None:
        envelope["usage"] = usage
    if provider:
        envelope["provider"] = provider
    return io.BytesIO(json.dumps(envelope).encode())


def run(replies, kind="extract", effort=None):
    with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), \
            patch.object(app, "REASONING_EFFORT", effort), \
            patch.object(app.urllib.request, "urlopen", side_effect=replies) as transport:
        try:
            return app.call_llm(kind, SOURCES, "2026-11-02"), transport, None
        except app.Problem as caught:
            return None, transport, caught


def payloads(transport):
    return [json.loads(call.args[0].data) for call in transport.call_args_list]


class RequestPayloadTests(unittest.TestCase):
    def test_default_request_is_unchanged_and_has_no_reasoning_setting(self):
        _, transport, _ = run([reply()])
        payload = payloads(transport)[0]
        self.assertNotIn("reasoning", payload)
        self.assertEqual(payload["max_tokens"], 6000)
        self.assertEqual(payload["provider"], {"require_parameters": True, "data_collection": "deny"})
        self.assertEqual(payload["response_format"]["type"], "json_schema")
        self.assertTrue(payload["response_format"]["json_schema"]["strict"])

    def test_suggestions_keep_their_smaller_limit(self):
        question = {"question": "How is the outline going?", "rationale": "It follows the note.", "source_id": "input",
                    "quote": "I will send Maya the revised outline."}
        _, transport, caught = run([reply({"items": [question]})], kind="suggest")
        self.assertIsNone(caught)
        self.assertEqual(payloads(transport)[0]["max_tokens"], 2500)

    def test_configured_effort_is_sent_as_the_documented_reasoning_object(self):
        _, transport, _ = run([reply()], effort="low")
        self.assertEqual(payloads(transport)[0]["reasoning"], {"effort": "low"})

    def test_only_documented_efforts_are_accepted(self):
        self.assertEqual([app.parse_effort(v) for v in ("low", " HIGH ", "medium")], ["low", "high", "medium"])
        self.assertEqual([app.parse_effort(v) for v in (None, "", "none", "minimal", "max", "banana")], [None] * 6)


class TruncationRetryTests(unittest.TestCase):
    def test_a_cut_off_reply_is_retried_once_with_low_effort_and_more_room(self):
        result, transport, caught = run([reply({}, finish="length"), reply()])
        self.assertIsNone(caught)
        self.assertEqual(result["items"][0]["text"], ITEM["text"])
        first, second = payloads(transport)
        self.assertNotIn("reasoning", first)
        self.assertEqual((second["reasoning"], second["max_tokens"]), ({"effort": "low"}, 12000))
        self.assertEqual(result["response_mode"], "strict_schema")  # the retry is not a plain-JSON fallback
        self.assertEqual((result["diagnostics"]["truncation_retry"], result["diagnostics"]["calls"]), (True, 2))

    def test_still_cut_off_after_the_retry_shows_the_truncation_message_with_diagnostics(self):
        result, transport, caught = run([reply({}, finish="length", usage={"completion_tokens": 6000, "completion_tokens_details": {"reasoning_tokens": 5990}}),
                                         reply({}, finish="length", usage={"completion_tokens": 12000})])
        self.assertIsNone(result)
        self.assertEqual(transport.call_count, 2)
        self.assertIn("truncated", str(caught))
        found = caught.diagnostics
        self.assertEqual((found["finish_reason"], found["calls"], found["truncation_retry"]), ("length", 2, True))
        self.assertEqual((found["completion_tokens"], found["reasoning_tokens"]), (18000, 5990))

    def test_a_normal_reply_is_never_retried(self):
        _, transport, _ = run([reply()])
        self.assertEqual(transport.call_count, 1)

    def test_truncation_retry_does_not_use_up_the_plain_json_fallback(self):
        bad = {"items": [dict(ITEM, quote="not in the note")], "complete": True, "warnings": []}
        result, transport, caught = run([reply({}, finish="length"), reply(bad), reply()])
        self.assertIsNone(caught)
        self.assertEqual(transport.call_count, 3)
        self.assertEqual(result["response_mode"], "json_object_validated")
        self.assertEqual(result["diagnostics"]["fallback_reason"], "validation_failed")


class DiagnosticsTests(unittest.TestCase):
    def test_success_records_finish_reason_tokens_cost_and_provider_without_note_text(self):
        usage = {"prompt_tokens": 900, "completion_tokens": 1500, "cost": 0.0007, "completion_tokens_details": {"reasoning_tokens": 1200}}
        result, _, _ = run([reply(usage=usage, provider="DeepInfra")])
        found = result["diagnostics"]
        self.assertEqual((found["finish_reason"], found["prompt_tokens"], found["completion_tokens"], found["reasoning_tokens"], found["cost"], found["provider"]),
                         ("stop", 900, 1500, 1200, 0.0007, "DeepInfra"))
        self.assertEqual(found["requested_effort"], "provider default")
        self.assertNotIn("SECRET-NOTE-MARKER", json.dumps(found))

    def test_missing_or_odd_usage_is_ignored(self):
        self.assertEqual(app.usage_numbers({}), {})
        self.assertEqual(app.usage_numbers({"usage": {"prompt_tokens": True, "completion_tokens": "5", "cost": None}}), {})
        self.assertEqual(app.usage_numbers({"usage": "nope"}), {})

    def test_fallback_reasons_are_recorded(self):
        schema = urllib.error.HTTPError("https://openrouter.ai/api", 400, "bad", {}, io.BytesIO(json.dumps({"error": {"code": "json_validate_failed", "message": "Failed to generate JSON"}}).encode()))
        result, _, _ = run([schema, reply()])
        self.assertEqual(result["diagnostics"]["fallback_reason"], "schema_rejected")
        result, _, _ = run([io.BytesIO(b"not json"), reply()])
        self.assertEqual(result["diagnostics"]["fallback_reason"], "unreadable_json")
        bad = {"items": [dict(ITEM, quote="not in the note")], "complete": True, "warnings": []}
        result, _, _ = run([reply(bad), reply()])
        self.assertEqual(result["diagnostics"]["fallback_reason"], "validation_failed")

    def test_no_fallback_means_empty_reason(self):
        result, _, _ = run([reply()])
        self.assertEqual(result["diagnostics"]["fallback_reason"], "")

    def test_failed_request_error_body_carries_diagnostics(self):
        _, _, caught = run([reply(bad := {"items": [dict(ITEM, quote="nope")], "complete": True, "warnings": []}), reply(bad)])
        self.assertIsNotNone(caught.diagnostics)
        self.assertEqual(caught.diagnostics["calls"], 2)


class RunnerSummaryTests(unittest.TestCase):
    def test_runner_summarises_diagnostics_from_recorded_runs(self):
        import evaluate_extraction as ev
        recorded = {"a": [
            {"items": [], "latency_s": 8.0, "diagnostics": {"finish_reason": "stop", "reasoning_tokens": 1000, "completion_tokens": 1500, "cost": 0.001, "provider": "X", "fallback_reason": "", "truncation_retry": False}},
            {"items": [], "latency_s": 20.0, "diagnostics": {"finish_reason": "stop", "reasoning_tokens": 5000, "completion_tokens": 6000, "cost": 0.003, "provider": "Y", "fallback_reason": "schema_rejected", "truncation_retry": True}},
            {"error": 502, "message": "truncated", "latency_s": 40.0, "diagnostics": {"finish_reason": "length", "reasoning_tokens": 6000, "completion_tokens": 6000, "cost": 0.002, "provider": "Y", "fallback_reason": "", "truncation_retry": True}}]}
        out = ev.summarize_diagnostics(recorded)
        self.assertEqual((out["calls_total"], out["truncated_final"], out["truncation_retries"], out["retries_that_recovered"]), (3, 1, 2, 1))
        self.assertEqual((out["plain_json_fallbacks"], out["fallback_reasons"]), (1, {"schema_rejected": 1}))
        self.assertEqual((out["reasoning_tokens"]["max"], out["latency_s"]["median"], out["total_cost_usd"]), (6000, 20.0, 0.006))
        self.assertIsNone(ev.summarize_diagnostics({"a": [{"items": []}]}))  # offline or older runs have none


if __name__ == "__main__":
    unittest.main()
