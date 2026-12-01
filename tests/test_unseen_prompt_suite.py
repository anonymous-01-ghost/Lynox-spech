"""Tests for the unseen Spanish paired-inference prompt suite."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "evaluation" / "prompts_es_unseen.json"


class UnseenSpanishPromptSuiteTest(unittest.TestCase):
    def test_prompt_suite_is_unique_and_independent(self):
        data = json.loads(PROMPTS.read_text(encoding="utf-8"))
        rows = data["prompts"]
        self.assertEqual(len(rows), 8)
        self.assertEqual(len({row["id"] for row in rows}), 8)
        self.assertFalse(data["contains_training_transcripts"])
        self.assertTrue(all(row["text"].strip() for row in rows))


if __name__ == "__main__":
    unittest.main()
