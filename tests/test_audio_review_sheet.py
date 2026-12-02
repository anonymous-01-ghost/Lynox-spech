"""Tests for the metadata-only human audio review workflow."""
import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "audio_review_sheet.py"
SPEC = importlib.util.spec_from_file_location("audio_review_sheet", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class AudioReviewSheetTests(unittest.TestCase):
    def setUp(self):
        self.manifest = ROOT / "data" / "manifests" / "approved_recordings.json"
        self.data = json.loads(self.manifest.read_text(encoding="utf-8"))

    def _write_template(self, path):
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=MODULE.COLUMNS)
            writer.writeheader()
            for item in self.data["recordings"]:
                writer.writerow({
                    "file": item["file"],
                    "split": item["split"],
                    "sha256": item["sha256"],
                    "duration_seconds": item["duration_seconds"],
                    "transcript": item["transcript"],
                    "auditory_quality": "PENDING",
                    "transcript_match": "PENDING",
                    "owner_reviewed": "NO",
                    "review_notes": "",
                })

    def test_template_contains_exact_manifest_and_starts_pending(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "review.csv"
            self.assertEqual(MODULE.create_template(self.manifest, target), 0)
            with target.open("r", encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 10)
            self.assertEqual(
                [row["file"] for row in rows],
                [row["file"] for row in self.data["recordings"]],
            )
            self.assertEqual(rows[0]["auditory_quality"], "PENDING")
            self.assertEqual(rows[0]["transcript_match"], "PENDING")
            self.assertEqual(rows[0]["owner_reviewed"], "NO")
            self.assertEqual(rows[0]["transcript"], self.data["recordings"][0]["transcript"])

    def test_all_owner_reviews_are_required_for_approval(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "review.csv"
            self._write_template(target)
            with target.open("r", encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            for row in rows:
                row["auditory_quality"] = "APPROVED"
                row["transcript_match"] = "MATCH"
                row["owner_reviewed"] = "YES"
            with target.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=MODULE.COLUMNS)
                writer.writeheader()
                writer.writerows(rows)

            report, code = MODULE.validate_sheet(self.manifest, target)
            self.assertEqual(code, 0)
            self.assertEqual(report["review_status"], "APPROVED")
            self.assertEqual(report["approved_recordings"], 10)
            self.assertFalse(report["training_authorized"])
            self.assertFalse(report["source_audio_modified"])

    def test_pending_template_does_not_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "review.csv"
            self._write_template(target)
            report, code = MODULE.validate_sheet(self.manifest, target)
            self.assertEqual(code, 2)
            self.assertEqual(report["review_status"], "PENDING")
            self.assertEqual(len(report["pending_recordings"]), 10)

    def test_rejected_recording_needs_review(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "review.csv"
            self._write_template(target)
            with target.open("r", encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            for row in rows:
                row["auditory_quality"] = "APPROVED"
                row["transcript_match"] = "MATCH"
                row["owner_reviewed"] = "YES"
            rows[2]["auditory_quality"] = "REJECTED"
            with target.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=MODULE.COLUMNS)
                writer.writeheader()
                writer.writerows(rows)

            report, code = MODULE.validate_sheet(self.manifest, target)
            self.assertEqual(code, 2)
            self.assertEqual(report["review_status"], "REVIEW_REQUIRED")
            self.assertIn(rows[2]["file"], report["rejected_recordings"])

    def test_changed_transcript_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "review.csv"
            self._write_template(target)
            with target.open("r", encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            rows[0]["transcript"] += " texto añadido"
            with target.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=MODULE.COLUMNS)
                writer.writeheader()
                writer.writerows(rows)

            report, code = MODULE.validate_sheet(self.manifest, target)
            self.assertEqual(code, 1)
            self.assertEqual(report["review_status"], "INVALID")
            self.assertTrue(any("transcript was changed" in e for e in report["errors"]))


if __name__ == "__main__":
    unittest.main()
