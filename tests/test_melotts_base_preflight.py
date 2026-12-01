"""Tests for MeloTTS base checkpoint preflight config validation."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "inspect_melotts_base.py"
SPEC = importlib.util.spec_from_file_location("inspect_melotts_base", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class MeloTtsBaseConfigTest(unittest.TestCase):
    def setUp(self):
        self.config = {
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

    def test_accepts_expected_spanish_model_config(self):
        self.assertEqual(MODULE.validate_base_config(self.config), [])

    def test_rejects_wrong_speaker_mapping_and_sample_rate(self):
        self.config["data"]["sampling_rate"] = 48000
        self.config["data"]["spk2id"]["ES"] = 2
        errors = MODULE.validate_base_config(self.config)
        self.assertTrue(any("44100" in error for error in errors))
        self.assertTrue(any("ES: 0" in error for error in errors))

    def test_inspects_embedding_shape_without_loading_weights(self):
        class TensorStub:
            shape = (256, 256)

        result = MODULE.inspect_payload({"model": {"emb_g.weight": TensorStub(), "other": object()}})
        self.assertEqual(result["speaker_embedding_shape"], [256, 256])
        self.assertEqual(result["speaker_embedding_key"], "emb_g.weight")


if __name__ == "__main__":
    unittest.main()
