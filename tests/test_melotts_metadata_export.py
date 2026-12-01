"""Tests for the split-preserving MeloTTS metadata exporter."""
import hashlib
import importlib.util
import json
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "prepare_melotts_metadata.py"
SPEC = importlib.util.spec_from_file_location("melotts_metadata", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class MeloMetadataExportTest(unittest.TestCase):
    def _make_wav(self, path: Path, seconds: int = 1) -> str:
        rate = 48000
        path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(3)
            wav.setframerate(rate)
            wav.writeframes(bytes([0, 0, 0]) * rate * seconds)
        h = hashlib.sha256(path.read_bytes()).hexdigest()
        return h

    def test_preserves_frozen_split_and_canonical_metadata_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            audio_dir = root / "audio"
            rows = []
            train_names = {"rec_02.wav", "rec_04.wav", "rec_05.wav", "rec_06.wav", "rec_07.wav", "rec_08.wav"}
            for i in range(1, 11):
                name = f"rec_{i:02d}.wav"
                digest = self._make_wav(audio_dir / name)
                rows.append({
                    "file": name,
                    "split": "TRAIN" if name in train_names else "VAL",
                    "duration_seconds": 1.0,
                    "sample_rate_hz": 48000,
                    "channels": 1,
                    "sample_format": "PCM_24",
                    "sha256": digest,
                    "transcript": f"Frase de prueba número {i}.",
                })
            manifest = {
                "recordings": rows,
                "training_authorized": False,
                "auditory_quality_status": "PENDING_REVIEW",
            }
            train, val, report = MODULE.verify_and_render(manifest, audio_dir)
            self.assertEqual(len(train.strip().splitlines()), 6)
            self.assertEqual(len(val.strip().splitlines()), 4)
            self.assertIn("|LYNOX|ES|Frase de prueba número 2.", train)
            self.assertIn("|LYNOX|ES|Frase de prueba número 1.", val)
            self.assertFalse(report["source_audio_copied"])
            self.assertFalse(report["source_audio_modified"])
            self.assertFalse(report["resampling_performed"])
            self.assertTrue(all(row["resampling_required"] for row in report["recordings"]))

    def test_rejects_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            audio_dir = root / "audio"
            rows = []
            for i in range(1, 11):
                name = f"rec_{i:02d}.wav"
                digest = self._make_wav(audio_dir / name)
                rows.append({
                    "file": name,
                    "split": "TRAIN" if i in {2,4,5,6,7,8} else "VAL",
                    "duration_seconds": 1.0,
                    "sample_rate_hz": 48000,
                    "channels": 1,
                    "sample_format": "PCM_24",
                    "sha256": "0" * 64 if i == 1 else digest,
                    "transcript": f"Texto {i}",
                })
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                MODULE.verify_and_render({"recordings": rows}, audio_dir)


if __name__ == "__main__":
    unittest.main()
