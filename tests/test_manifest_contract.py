"""Contract tests for the ten-recording Lynox-spech manifest."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "manifests" / "approved_recordings.json"


class DatasetManifestContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        cls.rows = cls.data["recordings"]

    def test_exactly_ten_sequential_recordings(self):
        self.assertEqual(len(self.rows), 10)
        self.assertEqual(
            [r["file"] for r in self.rows],
            [f"rec_{i:02d}.wav" for i in range(1, 11)],
        )

    def test_preserved_six_four_split(self):
        self.assertEqual(sum(r["split"] == "TRAIN" for r in self.rows), 6)
        self.assertEqual(sum(r["split"] == "VAL" for r in self.rows), 4)

    def test_audio_identity_metadata_is_complete(self):
        for row in self.rows:
            self.assertRegex(row["sha256"], re.compile(r"^[0-9a-f]{64}$"))
            self.assertEqual(row["sample_rate_hz"], 48000)
            self.assertEqual(row["channels"], 1)
            self.assertEqual(row["sample_format"], "PCM_24")
            self.assertGreater(row["duration_seconds"], 0)
            self.assertTrue(row["transcript"].strip())

    def test_duration_totals_match_split(self):
        train = sum(r["duration_seconds"] for r in self.rows if r["split"] == "TRAIN")
        val = sum(r["duration_seconds"] for r in self.rows if r["split"] == "VAL")
        self.assertAlmostEqual(train, 62.743, places=3)
        self.assertAlmostEqual(val, 34.022, places=3)
        self.assertAlmostEqual(train + val, 96.765, places=3)

    def test_pending_gates_are_not_accidentally_opened(self):
        self.assertFalse(self.data["training_authorized"])
        self.assertFalse(self.data["production_approved"])
        self.assertEqual(self.data["auditory_quality_status"], "PENDING_REVIEW")

    def test_validation_rows_remain_validation_only(self):
        self.assertEqual(
            {r["file"] for r in self.rows if r["split"] == "VAL"},
            {"rec_01.wav", "rec_03.wav", "rec_09.wav", "rec_10.wav"},
        )


if __name__ == "__main__":
    unittest.main()
