#!/usr/bin/env python3
"""Read-only audit for the ten approved Lynox source recordings.

This tool never copies, renames, edits, or deletes source audio. It reports
file presence, SHA-256, and basic PCM WAV metadata for local review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import wave
from pathlib import Path

EXPECTED = [f"rec_{i:02d}.wav" for i in range(1, 11)]
TRAIN = {"rec_02.wav", "rec_04.wav", "rec_05.wav", "rec_06.wav", "rec_07.wav", "rec_08.wav"}
VAL = {"rec_01.wav", "rec_03.wav", "rec_09.wav", "rec_10.wav"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_wav(path: Path) -> dict:
    item = {
        "file": path.name,
        "exists": path.is_file(),
        "split": "TRAIN" if path.name in TRAIN else "VAL",
    }
    if not path.is_file():
        item["error"] = "missing"
        return item

    item["size_bytes"] = path.stat().st_size
    item["sha256"] = sha256_file(path)
    try:
        with wave.open(str(path), "rb") as wav:
            frames = wav.getnframes()
            rate = wav.getframerate()
            item.update({
                "channels": wav.getnchannels(),
                "sample_width_bytes": wav.getsampwidth(),
                "sample_rate_hz": rate,
                "frames": frames,
                "duration_seconds": round(frames / rate, 6) if rate else None,
                "compression": wav.getcomptype(),
            })
    except (wave.Error, EOFError) as exc:
        item["wav_error"] = str(exc)
    return item


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source_dir",
        nargs="?",
        type=Path,
        default=Path("datasets/lykenox/identity_voice/recording_v2/nuevos_audios"),
        help="Path to the original nuevos_audios directory",
    )
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()

    source_dir = args.source_dir.expanduser().resolve()
    results = [inspect_wav(source_dir / name) for name in EXPECTED]
    present = sum(1 for row in results if row["exists"])
    report = {
        "source_directory": str(source_dir),
        "expected_recordings": EXPECTED,
        "expected_count": len(EXPECTED),
        "present_count": present,
        "train_files": sorted(TRAIN),
        "validation_files": sorted(VAL),
        "read_only": True,
        "training_authorized": False,
        "recordings": results,
        "notes": [
            "This audit does not approve recordings for training.",
            "Review transcripts, speaker identity, consent, and auditory status separately.",
            "No source audio is copied or modified.",
        ],
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")

    return 0 if present == len(EXPECTED) and all("wav_error" not in row for row in results) else 1


if __name__ == "__main__":
    sys.exit(main())
