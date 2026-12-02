#!/usr/bin/env python3
"""Run a local CPU/GPU inference smoke test with the pinned Spanish base model.

The output is the stock Spanish speaker (ID 0), not the target identity.
This checks the local runtime before any adaptation is considered. It never
opens source recordings, changes model weights, or starts training.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
import wave
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPERIMENT = ROOT / "experiments" / "melotts_es_speaker_embedding_poc.json"
DEFAULT_TEXT = "Esta es una prueba local del modelo de voz en español."


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_config(config: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    data = config.get("data", {})
    model = config.get("model", {})
    checks = (
        (data.get("sampling_rate") == 44100, "Expected 44100 Hz sampling rate."),
        (data.get("n_speakers") == 256, "Expected 256 speaker rows."),
        (data.get("spk2id", {}).get("ES") == 0, "Expected Spanish base speaker ID 0."),
        (data.get("disable_bert") is True, "Expected disable_bert=true."),
        (model.get("gin_channels") == 256, "Expected gin_channels=256."),
        (model.get("use_spk_conditioned_encoder") is True,
         "Expected speaker-conditioned encoder."),
    )
    errors.extend(message for passed, message in checks if not passed)
    return errors


def validate_base_files(
    checkpoint: Path,
    config_path: Path,
    experiment: dict[str, Any],
) -> dict[str, str]:
    base = experiment["base_model"]
    if not checkpoint.is_file() or not config_path.is_file():
        raise FileNotFoundError("Checkpoint and config must both exist locally.")
    checkpoint_hash = sha256(checkpoint)
    if checkpoint.stat().st_size != int(base["checkpoint_size_bytes"]):
        raise ValueError("Checkpoint byte size differs from the pinned model artifact.")
    if checkpoint_hash != base["checkpoint_sha256"]:
        raise ValueError("Checkpoint SHA-256 differs from the pinned model artifact.")

    config_hash = sha256(config_path)
    expected_config_hash = base.get("config_sha256")
    if not expected_config_hash:
        raise ValueError(
            "Config SHA-256 is not pinned. Review download_report.json and set "
            "base_model.config_sha256 before running this smoke test."
        )
    if config_hash != expected_config_hash:
        raise ValueError("Config SHA-256 differs from the pinned experiment artifact.")

    config = json.loads(config_path.read_text(encoding="utf-8"))
    config_errors = validate_config(config)
    if config_errors:
        raise ValueError("Invalid Spanish config: " + "; ".join(config_errors))
    revision = base.get("revision")
    if not revision or revision == "main":
        raise ValueError("The experiment must pin an immutable model revision.")
    return {
        "checkpoint_sha256": checkpoint_hash,
        "config_sha256": config_hash,
        "revision": revision,
    }


def inspect_wave(path: Path) -> dict[str, Any]:
    try:
        with wave.open(str(path), "rb") as audio:
            sample_rate = audio.getframerate()
            frames = audio.getnframes()
            channels = audio.getnchannels()
            width = audio.getsampwidth()
    except (wave.Error, EOFError) as exc:
        raise ValueError(f"Generated output is not a readable PCM WAV: {exc}") from exc
    if sample_rate <= 0 or frames <= 0 or channels <= 0:
        raise ValueError("Generated WAV has invalid or empty audio metadata.")
    return {
        "sample_rate_hz": sample_rate,
        "channels": channels,
        "sample_width_bytes": width,
        "frames": frames,
        "duration_seconds": frames / sample_rate,
        "size_bytes": path.stat().st_size,
        "sha256": sha256(path),
    }


def run_smoke_test(
    checkpoint: Path,
    config_path: Path,
    output_dir: Path,
    experiment_path: Path = DEFAULT_EXPERIMENT,
    text: str = DEFAULT_TEXT,
    device: str = "cpu",
    model_factory=None,
) -> dict[str, Any]:
    checkpoint = Path(checkpoint).expanduser().resolve()
    config_path = Path(config_path).expanduser().resolve()
    output_dir = Path(output_dir).expanduser().resolve()
    if output_dir in (checkpoint.parent, config_path.parent):
        raise ValueError("Output directory must be separate from model artifacts.")
    if not text.strip():
        raise ValueError("Smoke-test text must not be empty.")

    experiment = json.loads(Path(experiment_path).read_text(encoding="utf-8"))
    hashes = validate_base_files(checkpoint, config_path, experiment)

    if model_factory is None:
        try:
            from melo.api import TTS
        except ImportError as exc:
            raise RuntimeError(
                "MeloTTS is not installed in this Python environment. "
                "Install the pinned local runtime before running inference."
            ) from exc
        model_factory = TTS

    load_started = time.perf_counter()
    tts = model_factory(
        language="ES",
        device=device,
        use_hf=False,
        config_path=str(config_path),
        ckpt_path=str(checkpoint),
    )
    load_seconds = time.perf_counter() - load_started
    speaker_id = int(tts.hps.data.spk2id["ES"])
    expected_speaker_id = int(experiment["base_model"]["expected_reference_speaker_id"])
    if speaker_id != expected_speaker_id:
        raise RuntimeError(
            f"Runtime speaker map mismatch: expected {expected_speaker_id}, got {speaker_id}"
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "base_es_smoke_test.wav"
    inference_started = time.perf_counter()
    tts.tts_to_file(
        text,
        speaker_id,
        str(output_path),
        speed=1.0,
        quiet=True,
    )
    inference_seconds = time.perf_counter() - inference_started
    audio = inspect_wave(output_path)
    if audio["sample_rate_hz"] != 44100:
        raise RuntimeError(
            f"Runtime output sample rate mismatch: expected 44100, got {audio['sample_rate_hz']}"
        )

    report = {
        "status": "BASE_MODEL_INFERENCE_OK",
        "model": experiment["base_model"]["checkpoint"],
        "revision": hashes["revision"],
        "checkpoint_sha256": hashes["checkpoint_sha256"],
        "config_sha256": hashes["config_sha256"],
        "device": device,
        "speaker_id": speaker_id,
        "speaker_identity": "stock_pretrained_spanish_voice_not_target_identity",
        "text": text,
        "model_load_seconds": load_seconds,
        "inference_seconds": inference_seconds,
        "audio": audio,
        "real_time_factor": inference_seconds / audio["duration_seconds"],
        "reference_audio_used": False,
        "training_performed": False,
        "model_weights_modified": False,
        "source_recordings_accessed": False,
        "output_wav": str(output_path),
    }
    report_path = output_dir / "base_smoke_test_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    report["report_path"] = str(report_path)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "workspace" / "base_smoke_test")
    parser.add_argument("--experiment", type=Path, default=DEFAULT_EXPERIMENT)
    parser.add_argument("--device", choices=("cpu", "cuda", "mps"), default="cpu")
    parser.add_argument("--text", default=DEFAULT_TEXT)
    args = parser.parse_args()
    report = run_smoke_test(
        args.checkpoint,
        args.config,
        args.output_dir,
        args.experiment,
        args.text,
        args.device,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
