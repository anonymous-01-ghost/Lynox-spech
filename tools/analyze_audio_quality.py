#!/usr/bin/env python3
"""Read-only acoustic diagnostics for the ten approved PCM WAV recordings.

Reports peak/RMS level, near-clipping, DC offset and quiet-frame ratio.
This is a technical screening aid, not a substitute for listening or approval.
"""
from __future__ import annotations

import argparse
import json
import math
import wave
from pathlib import Path

EXPECTED = [f"rec_{i:02d}.wav" for i in range(1, 11)]
FULL_SCALE_24 = 8_388_607
FRAME_MS = 20
QUIET_DBFS = -60.0
CLIP_THRESHOLD = 0.999


def decode_pcm24_mono(raw: bytes):
    if len(raw) % 3:
        raise ValueError("PCM24 data length is not divisible by 3")
    for i in range(0, len(raw), 3):
        value = raw[i] | (raw[i + 1] << 8) | (raw[i + 2] << 16)
        if value & 0x800000:
            value -= 1 << 24
        yield value


def inspect(path: Path) -> dict:
    result = {"file": path.name, "exists": path.is_file()}
    if not path.is_file():
        result["error"] = "missing"
        return result

    with wave.open(str(path), "rb") as wav:
        channels = wav.getnchannels()
        width = wav.getsampwidth()
        rate = wav.getframerate()
        frames_total = wav.getnframes()
        result.update({
            "channels": channels,
            "sample_width_bytes": width,
            "sample_rate_hz": rate,
            "duration_seconds": round(frames_total / rate, 3) if rate else None,
            "compression": wav.getcomptype(),
        })
        if channels != 1 or width != 3 or wav.getcomptype() != "NONE":
            result["error"] = "expected mono, uncompressed PCM_24"
            return result

        frame_samples = max(1, round(rate * FRAME_MS / 1000))
        sum_sq = 0.0
        sum_values = 0
        sample_count = 0
        peak = 0
        clipped = 0
        quiet_frames = 0
        frame_count = 0

        while True:
            raw = wav.readframes(frame_samples)
            if not raw:
                break
            samples = list(decode_pcm24_mono(raw))
            if not samples:
                continue
            frame_peak = max(abs(v) for v in samples)
            frame_sum_sq = sum(float(v) * v for v in samples)
            peak = max(peak, frame_peak)
            clipped += sum(1 for v in samples if abs(v) >= FULL_SCALE_24 * CLIP_THRESHOLD)
            sum_sq += frame_sum_sq
            sum_values += sum(samples)
            sample_count += len(samples)
            frame_count += 1
            frame_rms = math.sqrt(frame_sum_sq / len(samples))
            frame_db = 20 * math.log10(max(frame_rms / FULL_SCALE_24, 1e-12))
            if frame_db <= QUIET_DBFS:
                quiet_frames += 1

    rms = math.sqrt(sum_sq / sample_count) if sample_count else 0.0
    result.update({
        "peak_dbfs": round(20 * math.log10(max(peak / FULL_SCALE_24, 1e-12)), 2),
        "rms_dbfs": round(20 * math.log10(max(rms / FULL_SCALE_24, 1e-12)), 2),
        "dc_offset_percent_fs": round((sum_values / sample_count) / FULL_SCALE_24 * 100, 4) if sample_count else None,
        "near_clipped_samples": clipped,
        "near_clipped_percent": round(clipped / sample_count * 100, 5) if sample_count else 0,
        "quiet_frame_ratio_percent": round(quiet_frames / frame_count * 100, 2) if frame_count else None,
        "quiet_frame_threshold_dbfs": QUIET_DBFS,
        "analysis_frame_ms": FRAME_MS,
        "read_only": True,
        "requires_human_listening": True,
    })
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio_dir", type=Path, help="Original nuevos_audios directory")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()
    rows = [inspect(args.audio_dir / name) for name in EXPECTED]
    report = {
        "audio_directory": str(args.audio_dir.resolve()),
        "recordings_expected": len(EXPECTED),
        "recordings_inspected": sum(1 for row in rows if row.get("exists")),
        "automatic_quality_approval": False,
        "training_authorized": False,
        "recordings": rows,
        "limitations": [
            "Metrics are screening signals, not a quality score.",
            "Quiet frames may be natural pauses; do not trim automatically.",
            "Clipping thresholds do not replace listening.",
            "No audio is changed, copied, or normalized.",
        ],
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    return 1 if any(row.get("error") for row in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
