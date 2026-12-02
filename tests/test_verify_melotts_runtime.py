"""Tests for the local MeloTTS runtime inspection helper."""
import importlib.util
import unittest
import sys
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "verify_melotts_runtime.py"
SPEC = importlib.util.spec_from_file_location("verify_melotts_runtime", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class RuntimeInspectionTests(unittest.TestCase):
    def test_reports_missing_runtime_without_claiming_ready(self):
        with patch.object(MODULE.importlib, "import_module", side_effect=ImportError("missing")):
            report = MODULE.inspect_runtime()
        self.assertEqual(report["status"], "RUNTIME_NOT_READY")
        self.assertFalse(report["checkpoint_loaded"])
        self.assertFalse(report["training_started"])
        self.assertGreaterEqual(len(report["errors"]), 2)

    def test_reports_runtime_api_and_dependencies(self):
        class FakeTTS:
            def __init__(self, language, device="auto", use_hf=True,
                         config_path=None, ckpt_path=None):
                pass

            def tts_to_file(self, text, speaker_id, output_path=None,
                            speed=1.0, quiet=False):
                pass

        fake_api = SimpleNamespace(TTS=FakeTTS, __file__=__file__)
        fake_soundfile = SimpleNamespace(__version__="test")
        fake_torch = SimpleNamespace(
            __version__="test",
            cuda=SimpleNamespace(is_available=lambda: False),
            version=SimpleNamespace(cuda=None),
            backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: False)),
            get_num_threads=lambda: 1,
        )

        def fake_import(name):
            if name == "melo.api":
                return fake_api
            if name == "soundfile":
                return fake_soundfile
            if name == "torch":
                return fake_torch
            raise ImportError(name)

        with patch.object(MODULE.importlib, "import_module", side_effect=fake_import):
            with patch.dict(sys.modules, {
                "torch": fake_torch,
                "soundfile": fake_soundfile,
            }):
                report = MODULE.inspect_runtime()

        self.assertEqual(report["status"], "RUNTIME_READY_FOR_BASE_SMOKE_TEST")
        self.assertEqual(report["checks"]["tts_api"], "PASS")
        self.assertFalse(report["source_recordings_accessed"])

    def test_rejects_api_with_missing_constructor_parameter(self):
        class IncompatibleTTS:
            def __init__(self, language):
                pass

            def tts_to_file(self, text, speaker_id, output_path=None):
                pass

        fake_api = SimpleNamespace(TTS=IncompatibleTTS, __file__=__file__)
        fake_torch = SimpleNamespace(
            __version__="test",
            cuda=SimpleNamespace(is_available=lambda: False),
            version=SimpleNamespace(cuda=None),
            backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: False)),
            get_num_threads=lambda: 1,
        )
        fake_soundfile = SimpleNamespace(__version__="test")

        def fake_import(name):
            if name == "melo.api":
                return fake_api
            if name == "torch":
                return fake_torch
            if name == "soundfile":
                return fake_soundfile
            raise ImportError(name)

        with patch.object(MODULE.importlib, "import_module", side_effect=fake_import):
            with patch.dict(sys.modules, {
                "torch": fake_torch,
                "soundfile": fake_soundfile,
            }):
                report = MODULE.inspect_runtime()
        self.assertEqual(report["status"], "RUNTIME_NOT_READY")
        self.assertIn("incompatible", report["checks"]["tts_api"].lower())


if __name__ == "__main__":
    unittest.main()
