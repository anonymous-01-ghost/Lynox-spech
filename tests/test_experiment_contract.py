"""Tests for the fail-closed model-adaptation experiment contract."""
import importlib.util
import json
import tempfile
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


    def test_training_requires_a_real_approved_review_report(self):
        with tempfile.TemporaryDirectory() as temp:
            report_path = Path(temp) / "audio_review_report.json"
            report_path.write_text(json.dumps({
                "dataset_id": "lynox_identity_voice_recording_v2_nuevos_audios",
                "review_status": "PENDING",
                "expected_recordings": 10,
                "approved_recordings": 0,
                "pending_recordings": [f"rec_{i:02d}.wav" for i in range(1, 11)],
                "rejected_recordings": [],
                "source_audio_modified": False,
                "source_audio_uploaded": False,
                "training_authorized": False,
            }), encoding="utf-8")
            report, code = MODULE.evaluate(self.config_path, True, report_path)
            self.assertEqual(code, 2)
            self.assertEqual(report["human_audio_review_status"], "PENDING")
            self.assertTrue(any("not APPROVED" in item for item in report["training_blockers"]))

    def test_approved_review_report_does_not_grant_training_authorization(self):
        with tempfile.TemporaryDirectory() as temp:
            report_path = Path(temp) / "audio_review_report.json"
            report_path.write_text(json.dumps({
                "dataset_id": "lynox_identity_voice_recording_v2_nuevos_audios",
                "review_status": "APPROVED",
                "expected_recordings": 10,
                "approved_recordings": 10,
                "pending_recordings": [],
                "rejected_recordings": [],
                "source_audio_modified": False,
                "source_audio_uploaded": False,
                "training_authorized": False,
            }), encoding="utf-8")
            report, code = MODULE.evaluate(self.config_path, True, report_path)
            self.assertEqual(code, 2)
            self.assertEqual(report["human_audio_review_status"], "APPROVED")
            self.assertTrue(any("Training authorization is not granted" in item for item in report["training_blockers"]))

    def test_review_report_for_different_dataset_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            report_path = Path(temp) / "audio_review_report.json"
            report_path.write_text(json.dumps({
                "dataset_id": "another_dataset",
                "review_status": "APPROVED",
                "expected_recordings": 10,
                "approved_recordings": 10,
                "pending_recordings": [],
                "rejected_recordings": [],
                "source_audio_modified": False,
                "source_audio_uploaded": False,
                "training_authorized": False,
            }), encoding="utf-8")
            report, code = MODULE.evaluate(self.config_path, True, report_path)
            self.assertEqual(code, 2)
            self.assertTrue(any("different dataset" in item for item in report["training_blockers"]))


    def test_training_requires_local_base_model_preflight(self):
        with tempfile.TemporaryDirectory() as temp:
            review_path = Path(temp) / "audio_review_report.json"
            review_path.write_text(json.dumps({
                "dataset_id": "lynox_identity_voice_recording_v2_nuevos_audios",
                "review_status": "APPROVED",
                "expected_recordings": 10,
                "approved_recordings": 10,
                "pending_recordings": [],
                "rejected_recordings": [],
                "source_audio_modified": False,
                "source_audio_uploaded": False,
                "training_authorized": False,
            }), encoding="utf-8")
            report, code = MODULE.evaluate(self.config_path, True, review_path)
            self.assertEqual(code, 2)
            self.assertEqual(report["base_model_preflight_status"], "NOT_CHECKED")
            self.assertTrue(any("inspection report path was not supplied" in item for item in report["training_blockers"]))

    def test_mismatched_local_checkpoint_preflight_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            review_path = Path(temp) / "audio_review_report.json"
            base_path = Path(temp) / "base_preflight.json"
            review_path.write_text(json.dumps({
                "dataset_id": "lynox_identity_voice_recording_v2_nuevos_audios",
                "review_status": "APPROVED",
                "expected_recordings": 10,
                "approved_recordings": 10,
                "pending_recordings": [],
                "rejected_recordings": [],
                "source_audio_modified": False,
                "source_audio_uploaded": False,
                "training_authorized": False,
            }), encoding="utf-8")
            base_path.write_text(json.dumps({
                "status": "PASS",
                "revision": "21959a656dc219a1af015f8c9c1b2bdcee9022b5",
                "checkpoint_sha256": "0" * 64,
                "config_sha256": "1" * 64,
                "config_hash_is_pinned": True,
                "config_hash_matches": True,
                "config_matches_pinned_checkpoint": True,
            }), encoding="utf-8")
            report, code = MODULE.evaluate(self.config_path, True, review_path, base_path)
            self.assertEqual(code, 2)
            self.assertTrue(any("checkpoint SHA-256 does not match" in item for item in report["training_blockers"]))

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
