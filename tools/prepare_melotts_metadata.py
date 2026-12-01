#!/usr/bin/env python3
"""Prepare split-preserving MeloTTS metadata without copying or modifying WAVs.

The output lists are input for a Lynox-controlled preprocessing adapter, not
for MeloTTS' default random-split preprocessor. All source hashes and WAV
headers are verified before metadata is written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data" / "manifests" / "approved_recordings.json"
EXPECTED_FILES = [f"rec_{i:02d}.wav" for i in range(1, 11)]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_and_render(manifest: dict, audio_dir: Path) -> tuple[str, str, dict]:
    rows = manifest.get("recordings", [])
    if len(rows) != 10 or [row.get("file") for row in rows] != EXPECTED_FILES:
        raise ValueError("Expected the exact ordered rec_01.wav ... rec_10.wav manifest.")

    train_lines: list[str] = []
    val_lines: list[str] = []
    details: list[dict] = []

    for row in rows:
        audio_path = (audio_dir / row["file"]).resolve()
        if not audio_path.is_file():
            raise FileNotFoundError(f"Missing source WAV: {audio_path}")
        observed_sha = sha256(audio_path)
        if observed_sha != row["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {row['file']}")

        try:
            with wave.open(str(audio_path), "rb") as wav:
                observed = {
                    "sample_rate_hz": wav.getframerate(),
                    "channels": wav.getnchannels(),
                    "sample_width_bytes": wav.getsampwidth(),
                    "duration_seconds": round(wav.getnframes() / wav.getframerate(), 3),
                    "compression": wav.getcomptype(),
                }
        except (wave.Error, EOFError) as exc:
            raise ValueError(f"Invalid WAV {row['file']}: {exc}") from exc

        expected = {
            "sample_rate_hz": row["sample_rate_hz"],
            "channels": row["channels"],
            "sample_width_bytes": 3,
            "duration_seconds": row["duration_seconds"],
            "compression": "NONE",
        }
        if observed != expected:
            raise ValueError(
                f"WAV metadata mismatch for {row['file']}: expected={expected}, observed={observed}"
            )
        if "|" in row["transcript"]:
            raise ValueError(f"Transcript contains MeloTTS metadata delimiter: {row['file']}")

        # MeloTTS' raw metadata format is: audio_path|speaker|language|text.
        # Use an explicit speaker label; do not allow a later random split.
        line = f"{audio_path}|LYNOX|ES|{row['transcript']}"
        if row["split"] == "TRAIN":
            train_lines.append(line)
        elif row["split"] == "VAL":
            val_lines.append(line)
        else:
            raise ValueError(f"Unknown split for {row['file']}: {row['split']}")

        details.append({
            "file": row["file"],
            "split": row["split"],
            "sha256": observed_sha,
            "source_sample_rate_hz": observed["sample_rate_hz"],
            "model_target_sample_rate_hz": 44100,
            "resampling_required": observed["sample_rate_hz"] != 44100,
            "duration_seconds": observed["duration_seconds"],
        })

    if len(train_lines) != 6 or len(val_lines) != 4:
        raise ValueError(f"Frozen split mismatch: TRAIN={len(train_lines)}, VAL={len(val_lines)}")

    report = {
        "status": "SOURCE_VERIFIED_METADATA_READY",
        "speaker_label": "LYNOX",
        "language": "ES",
        "train_count": len(train_lines),
        "validation_count": len(val_lines),
        "source_audio_copied": False,
        "source_audio_modified": False,
        "source_audio_deleted": False,
        "training_authorized": bool(manifest.get("training_authorized", False)),
        "auditory_quality_status": manifest.get("auditory_quality_status"),
        "metadata_format": "absolute_audio_path|speaker|language|canonical_owner_transcript",
        "target_sample_rate_hz": 44100,
        "resampling_performed": False,
        "recordings": details,
        "important": [
            "These lists preserve the approved TRAIN/VAL split.",
            "Do not run MeloTTS preprocess_text.py on the combined list: its default behavior randomly creates a per-speaker validation split.",
            "Do not run the upstream data loader against source WAV paths until its .bert.pt/.spec.pt cache writes have been redirected to an isolated workspace.",
            "No audio has been resampled, copied, normalized, or used for training by this tool.",
        ],
    }
    return "\n".join(train_lines) + "\n", "\n".join(val_lines) + "\n", report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio_dir", type=Path, help="Original nuevos_audios directory")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "workspace" / "melotts_es")
    args = parser.parse_args()

    audio_dir = args.audio_dir.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    if not audio_dir.is_dir():
        parser.error(f"Audio directory does not exist: {audio_dir}")
    if output_dir == audio_dir or audio_dir in output_dir.parents:
        parser.error("Output directory must not be inside the source audio directory.")

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    train, val, report = verify_and_render(manifest, audio_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "train.raw.list").write_text(train, encoding="utf-8")
    (output_dir / "validation.raw.list").write_text(val, encoding="utf-8")
    (output_dir / "source_preparation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": report["status"],
        "output_dir": str(output_dir),
        "train_count": report["train_count"],
        "validation_count": report["validation_count"],
        "source_audio_modified": False,
        "training_authorized": report["training_authorized"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
