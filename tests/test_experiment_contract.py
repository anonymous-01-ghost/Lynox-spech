"""Tests for the fail-closed model-adaptation experiment contract."""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "validate_experiment_contract.py"
SPEC = importlib.util.spec_from_file_location("experiment_contract", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ExperimentContractTest(unittest.TestCase):
    def setUp(self):
        self.config_path = ROOT / "experiments" / "melotts_es_speaker_embedding_poc.json"

    def test_design_is_structurally_valid_but_training_is_blocked(self):
        report, code = MODULE.evaluate(self.config_path, False)
        self.assertEqual(code, 0)
        self.assertEqual(report["design_contract"], "PASS")
        self.assertEqual(report["training_readiness"], "BLOCKED")
        self.assertEqual(report["train_recordings"], 6)
        self.assertEqual(report["validation_recordings"], 4)
        self.assertFalse(report["training_started"])

    def test_training_mode_fails_closed(self):
        report, code = MODULE.evaluate(self.config_path, True)
        self.assertEqual(code, 2)
        self.assertEqual(report["training_readiness"], "BLOCKED")
        self.assertTrue(report["training_blockers"])

    def test_validation_split_is_not_leaked_into_training(self):
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["train_files"].append("rec_01.wav")
        temp_path = ROOT / "experiments" / "_invalid_test_config.json"
        try:
            temp_path.write_text(json.dumps(config), encoding="utf-8")
            report, code = MODULE.evaluate(temp_path, False)
            self.assertEqual(code, 1)
            self.assertEqual(report["design_contract"], "FAIL")
        finally:
            temp_path.unlink(missing_ok=True)

    def test_reference_wav_is_not_an_inference_requirement(self):
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["adaptation"]["reference_audio_required_at_inference"] = True
        temp_path = ROOT / "experiments" / "_invalid_test_config.json"
        try:
            temp_path.write_text(json.dumps(config), encoding="utf-8")
            report, code = MODULE.evaluate(temp_path, False)
            self.assertEqual(code, 1)
            self.assertIn("Inference must not require a reference WAV.", report["errors"])
        finally:
            temp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
