"""Tests for pinned MeloTTS model download and integrity checks."""
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "download_melotts_base.py"
SPEC = importlib.util.spec_from_file_location("download_melotts_base", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FakeResponse(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class MeloTtsDownloaderTests(unittest.TestCase):
    def test_download_verifies_sha_and_size_and_publishes_atomically(self):
        content = b"tiny-checkpoint"
        digest = hashlib.sha256(content).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "checkpoint.pth"
            with patch.object(MODULE, "urlopen", return_value=FakeResponse(content)):
                report = MODULE.download_file(
                    "https://example.invalid/checkpoint.pth",
                    target,
                    expected_sha256=digest,
                    expected_size=len(content),
                )
            self.assertEqual(target.read_bytes(), content)
            self.assertEqual(report["sha256"], digest)
            self.assertFalse(report["reused_existing_file"])
            self.assertFalse(target.with_name(target.name + ".part").exists())

    def test_rejects_hash_mismatch_and_removes_partial(self):
        content = b"not-the-pinned-model"
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "checkpoint.pth"
            with patch.object(MODULE, "urlopen", return_value=FakeResponse(content)):
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    MODULE.download_file(
                        "https://example.invalid/checkpoint.pth",
                        target,
                        expected_sha256="0" * 64,
                        expected_size=len(content),
                    )
            self.assertFalse(target.exists())
            self.assertFalse(target.with_name(target.name + ".part").exists())

    def test_rejects_size_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "checkpoint.pth"
            with patch.object(MODULE, "urlopen", return_value=FakeResponse(b"abc")):
                with self.assertRaisesRegex(ValueError, "size mismatch"):
                    MODULE.download_file(
                        "https://example.invalid/checkpoint.pth",
                        target,
                        expected_size=9,
                    )
            self.assertFalse(target.exists())

    def test_accepts_expected_spanish_config(self):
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
        self.assertEqual(MODULE.validate_config(config), [])

    def test_rejects_wrong_model_config(self):
        errors = MODULE.validate_config({
            "data": {"sampling_rate": 48000, "spk2id": {"ES": 2}},
            "model": {"gin_channels": 192},
        })
        self.assertGreaterEqual(len(errors), 3)


if __name__ == "__main__":
    unittest.main()
