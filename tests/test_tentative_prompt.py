"""Issue #49: the extraction prompt must propose tentative steps and must not leak evaluation notes.

These check the prompt text only. They say nothing about how a live model follows it; see docs/evaluation.md.
"""
import io
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app

OLD_SENTENCE = "return no item for it"


def note_texts():
    texts = []
    for name in ("extraction_eval_set.json", "tentative_guard_cases.json", "idle_remark_cases.json"):
        texts += [c["text"].lower() for c in json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))["cases"]]
    return texts


class TentativeRuleTests(unittest.TestCase):
    def sent_prompt(self):
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"items": [], "complete": True, "warnings": []})}}]}
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["body"] = json.loads(request.data)
            return io.BytesIO(json.dumps(envelope).encode())

        sources = [{"id": "input", "text": "No work today."}]
        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            app.call_llm("extract", sources, "2026-12-01")
        return captured["body"]["messages"][0]["content"]

    def test_extraction_prompt_carries_the_new_rule_and_not_the_old_one(self):
        prompt = self.sent_prompt()
        self.assertIn(app.TENTATIVE_RULE, prompt)
        self.assertNotIn(OLD_SENTENCE, prompt.lower())
        self.assertNotIn("it would be nice to catch up sometime", prompt)

    def test_rule_asks_for_the_uncertainty_note_the_timing_field_and_no_invented_date(self):
        rule = app.TENTATIVE_RULE
        for needle in ("return an item", "next_action", "time_window holds", "without the timing words", "unless the note gives a specific date or says today or tomorrow",
                       "uncertainty says it is tentative", "Never invent a scheduled step", "Not items:",
                       "never file them as completed_context", "past regrets",
                       "offers or suggests a specific step", "does not stop a specific step named beside it", "a note that names no step returns nothing",
                       "a prediction about what someone else may do"):
            self.assertIn(needle, rule)

    def test_rule_does_not_blank_every_due_date(self):
        # v1b said "due_date null" for all items; "tomorrow" then lost its date on a note with no tentative step (#49).
        self.assertNotIn("due_date null.", app.TENTATIVE_RULE)
        self.assertIn("For a tentative item the due_date stays null", app.TENTATIVE_RULE)

    def test_suggestion_prompt_does_not_carry_the_extraction_rule(self):
        envelope = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"items": []})}}]}
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["body"] = json.loads(request.data)
            return io.BytesIO(json.dumps(envelope).encode())

        sources = [{"id": "contact", "text": "Maya Chen, Harbor Analytics."}]
        with patch.dict(app.os.environ, {"OPENROUTER_API_KEY": "test-only"}), patch.object(app.urllib.request, "urlopen", fake_urlopen):
            app.call_llm("suggest", sources, "2026-12-01")
        self.assertNotIn(app.TENTATIVE_RULE, captured["body"]["messages"][0]["content"])

    def test_examples_do_not_appear_in_any_evaluation_or_guard_note(self):
        examples = re.findall(r"'([^']{12,})'", app.TENTATIVE_RULE)
        self.assertGreaterEqual(len(examples), 4)
        texts = note_texts()
        for example in examples:
            key = example.lower()
            with self.subTest(example=example):
                self.assertFalse(any(key in text for text in texts))
                # Also guard against a near copy: no run of four consecutive words is shared with any note.
                words = key.split()
                for i in range(len(words) - 3):
                    run = " ".join(words[i:i + 4])
                    self.assertFalse(any(run in text for text in texts), run)


if __name__ == "__main__":
    unittest.main()
