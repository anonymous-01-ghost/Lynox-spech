#!/usr/bin/env python3
"""Validate the Lynox-spech metadata manifest against the original WAV files.

Read-only: does not modify or copy recordings. Standard library only.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
import wave
from pathlib import Path

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio_dir", type=Path, help="Original nuevos_audios directory")
    p.add_argument("--manifest", type=Path, default=Path("data/manifests/approved_recordings.json"))
    args = p.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    errors, checked = [], []
    rows = manifest["recordings"]
    if len(rows) != 10:
        errors.append(f"Expected exactly 10 manifest entries; found {len(rows)}")
    if len({r["file"] for r in rows}) != len(rows):
        errors.append("Duplicate filenames in manifest")

    train = [r for r in rows if r["split"] == "TRAIN"]
    val = [r for r in rows if r["split"] == "VAL"]
    if len(train) != 6 or len(val) != 4:
        errors.append(f"Split mismatch: TRAIN={len(train)}, VAL={len(val)}")

    for row in rows:
        path = args.audio_dir / row["file"]
        if not path.is_file():
            errors.append(f"Missing file: {path}")
            continue
        actual_hash = sha256(path)
        if actual_hash != row["sha256"]:
            errors.append(f"SHA-256 mismatch: {row['file']}")
            continue
        try:
            with wave.open(str(path), "rb") as wav:
                observed = {
                    "sample_rate_hz": wav.getframerate(),
                    "channels": wav.getnchannels(),
                    "sample_width_bytes": wav.getsampwidth(),
                    "duration_seconds": round(wav.getnframes() / wav.getframerate(), 3),
                    "compression": wav.getcomptype(),
                }
        except (wave.Error, EOFError) as exc:
            errors.append(f"Invalid WAV {row['file']}: {exc}")
            continue
        expected = {
            "sample_rate_hz": row["sample_rate_hz"],
            "channels": row["channels"],
            "sample_width_bytes": 3,
            "duration_seconds": row["duration_seconds"],
            "compression": "NONE",
        }
        if observed != expected:
            errors.append(f"Metadata mismatch {row['file']}: expected={expected}, actual={observed}")
            continue
        checked.append(row["file"])

    result = {
        "manifest": str(args.manifest),
        "audio_directory": str(args.audio_dir),
        "expected": len(rows),
        "verified": len(checked),
        "verified_files": checked,
        "errors": errors,
        "read_only": True,
        "training_authorized": manifest.get("training_authorized", False),
        "auditory_quality_status": manifest.get("auditory_quality_status"),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
