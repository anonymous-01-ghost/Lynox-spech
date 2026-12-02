"""Unit tests for the local MeloTTS base inference smoke-test harness."""
import hashlib
import importlib.util
import json
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "smoke_test_melotts_base.py"
SPEC = importlib.util.spec_from_file_location("smoke_test_melotts_base", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class BaseSmokeTestTests(unittest.TestCase):
    def _write_valid_artifacts(self, directory):
        checkpoint = directory / "checkpoint.pth"
        checkpoint.write_bytes(b"verified tiny checkpoint for helper test")
        config = {
            "data": {
                "sampling_rate": 44100,
                "n_speakers": 256,
                "spk2id": {"ES": 0},
                "disable_bert": True,
            },
            "model": {
                "gin_channels": 256,
                "use_spk_conditioned_encoder": True,
            },
        }
        config_path = directory / "config.json"
        config_path.write_text(json.dumps(config), encoding="utf-8")
        experiment = {
            "base_model": {
                "checkpoint": "test-melotts-spanish",
                "checkpoint_size_bytes": checkpoint.stat().st_size,
                "checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
                "revision": "a" * 40,
                "expected_reference_speaker_id": 0,
            }
        }
        return checkpoint, config_path, experiment

    def test_validates_pinned_local_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            checkpoint, config, experiment = self._write_valid_artifacts(Path(temporary))
            result = MODULE.validate_base_files(checkpoint, config, experiment)
            self.assertEqual(result["revision"], "a" * 40)

    def test_rejects_unpinned_config_hash(self):
        with tempfile.TemporaryDirectory() as temporary:
            checkpoint, config, experiment = self._write_valid_artifacts(Path(temporary))
            experiment["base_model"]["config_sha256"] = None
            with self.assertRaisesRegex(ValueError, "not pinned"):
                MODULE.validate_base_files(checkpoint, config, experiment)

    def test_rejects_checkpoint_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as temporary:
            checkpoint, config, experiment = self._write_valid_artifacts(Path(temporary))
            experiment["base_model"]["checkpoint_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                MODULE.validate_base_files(checkpoint, config, experiment)

    def test_inspects_valid_pcm_wav_and_duration(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "sample.wav"
            with wave.open(str(path), "wb") as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(44100)
                output.writeframes(b"\x00\x00" * 4410)
            info = MODULE.inspect_wave(path)
            self.assertEqual(info["sample_rate_hz"], 44100)
            self.assertAlmostEqual(info["duration_seconds"], 0.1)


    def test_runs_base_inference_with_mock_runtime_and_writes_report(self):
        from types import SimpleNamespace

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            checkpoint, config_path, experiment = self._write_valid_artifacts(root)
            experiment_path = root / "experiment.json"
            experiment_path.write_text(json.dumps(experiment), encoding="utf-8")

            class MockTTS:
                def __init__(self, **kwargs):
                    self.kwargs = kwargs
                    self.hps = SimpleNamespace(
                        data=SimpleNamespace(spk2id={"ES": 0})
                    )

                def tts_to_file(self, text, speaker_id, output_path, **kwargs):
                    self.last_text = text
                    self.last_speaker_id = speaker_id
                    with wave.open(output_path, "wb") as output:
                        output.setnchannels(1)
                        output.setsampwidth(2)
                        output.setframerate(44100)
                        output.writeframes(b"\\x00\\x00" * 4410)

            output_dir = root / "smoke"
            report = MODULE.run_smoke_test(
                checkpoint,
                config_path,
                output_dir,
                experiment_path=experiment_path,
                model_factory=MockTTS,
            )
            self.assertEqual(report["status"], "BASE_MODEL_INFERENCE_OK")
            self.assertFalse(report["training_performed"])
            self.assertFalse(report["reference_audio_used"])
            self.assertTrue((output_dir / "base_es_smoke_test.wav").is_file())
            self.assertTrue((output_dir / "base_smoke_test_report.json").is_file())


if __name__ == "__main__":
    unittest.main()
