"""Unit tests for read-only PCM24 audio diagnostics."""
import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "tools" / "analyze_audio_quality.py"
SPEC = importlib.util.spec_from_file_location("audio_quality", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class Pcm24DecoderTest(unittest.TestCase):
    def test_decodes_positive_and_negative_little_endian_samples(self):
        raw = bytes([
            0x01, 0x00, 0x00,       # +1
            0xFF, 0xFF, 0x7F,       # +8388607
            0x00, 0x00, 0x80,       # -8388608
            0xFF, 0xFF, 0xFF,       # -1
        ])
        self.assertEqual(
            list(MODULE.decode_pcm24_mono(raw)),
            [1, 8388607, -8388608, -1],
        )

    def test_rejects_incomplete_pcm24_sample(self):
        with self.assertRaises(ValueError):
            list(MODULE.decode_pcm24_mono(b"\x00\x01"))

    def test_clipping_threshold_is_below_full_scale(self):
        self.assertGreater(MODULE.CLIP_THRESHOLD, 0.99)
        self.assertLess(MODULE.CLIP_THRESHOLD, 1.0)


if __name__ == "__main__":
    unittest.main()
