#!/usr/bin/env python3
"""Download the pinned Spanish MeloTTS base model into an isolated workspace.

The checkpoint is accepted only when both its published byte size and SHA-256
match the immutable experiment contract. The source WAV repository is never
read or modified by this tool.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "melotts_es_speaker_embedding_poc.json"
BLOCK_SIZE = 1024 * 1024
USER_AGENT = "Lynox-spech-model-fetch/1.0"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(BLOCK_SIZE), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_config(config: dict[str, Any]) -> list[str]:
    """Reject a downloaded config that is not the expected Spanish variant."""
    errors: list[str] = []
    data = config.get("data", {})
    model = config.get("model", {})
    checks = (
        (data.get("sampling_rate") == 44100, "sampling_rate must be 44100"),
        (data.get("n_speakers") == 256, "n_speakers must be 256"),
        (data.get("spk2id", {}).get("ES") == 0, "Spanish speaker ID must be 0"),
        (data.get("disable_bert") is True, "disable_bert must be true"),
        (model.get("gin_channels") == 256, "gin_channels must be 256"),
        (model.get("use_spk_conditioned_encoder") is True,
         "speaker-conditioned encoder must be enabled"),
    )
    errors.extend(message for passed, message in checks if not passed)
    return errors


def download_file(
    url: str,
    destination: Path,
    *,
    expected_sha256: str | None = None,
    expected_size: int | None = None,
    timeout: int = 60,
) -> dict[str, Any]:
    """Stream one URL to a .part file, verify it, then atomically publish it."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists():
        observed_hash = sha256(destination)
        observed_size = destination.stat().st_size
        if expected_sha256 and observed_hash != expected_sha256:
            raise ValueError(
                f"Existing file has wrong SHA-256: {destination} ({observed_hash})"
            )
        if expected_size is not None and observed_size != expected_size:
            raise ValueError(
                f"Existing file has wrong size: {destination} ({observed_size})"
            )
        return {
            "path": str(destination),
            "sha256": observed_hash,
            "size_bytes": observed_size,
            "reused_existing_file": True,
        }

    partial = destination.with_name(destination.name + ".part")
    if partial.exists():
        # No implicit resume: an interrupted partial is discarded before a
        # fresh request, avoiding accidental concatenation of HTTP responses.
        partial.unlink()

    request = Request(url, headers={"User-Agent": USER_AGENT})
    digest = hashlib.sha256()
    size = 0
    try:
        with urlopen(request, timeout=timeout) as response:
            status = getattr(response, "status", 200)
            if status != 200:
                raise RuntimeError(f"Unexpected HTTP status {status} for {url}")
            with partial.open("wb") as output:
                while True:
                    block = response.read(BLOCK_SIZE)
                    if not block:
                        break
                    size += len(block)
                    if expected_size is not None and size > expected_size:
                        raise ValueError(
                            f"Download exceeded expected size ({expected_size} bytes)"
                        )
                    digest.update(block)
                    output.write(block)

        observed_hash = digest.hexdigest()
        if expected_size is not None and size != expected_size:
            raise ValueError(
                f"Downloaded size mismatch: expected {expected_size}, got {size}"
            )
        if expected_sha256 and observed_hash != expected_sha256:
            raise ValueError(
                f"Downloaded SHA-256 mismatch: expected {expected_sha256}, got {observed_hash}"
            )
        os.replace(partial, destination)
    except Exception:
        partial.unlink(missing_ok=True)
        raise

    return {
        "path": str(destination),
        "sha256": observed_hash,
        "size_bytes": size,
        "reused_existing_file": False,
    }


def download_pinned_model(
    output_dir: Path,
    experiment_path: Path = EXPERIMENT,
    timeout: int = 60,
) -> dict[str, Any]:
    experiment = json.loads(Path(experiment_path).read_text(encoding="utf-8"))
    base = experiment["base_model"]
    revision = base["revision"]
    checkpoint_url = base["checkpoint_source"]
    config_url = base["config_source"]
    if revision not in checkpoint_url or revision not in config_url:
        raise ValueError("Model URLs must contain the immutable revision from the experiment")

    output_dir = Path(output_dir).expanduser().resolve()
    checkpoint_path = output_dir / "checkpoint.pth"
    config_path = output_dir / "config.json"

    checkpoint = download_file(
        checkpoint_url,
        checkpoint_path,
        expected_sha256=base["checkpoint_sha256"],
        expected_size=int(base["checkpoint_size_bytes"]),
        timeout=timeout,
    )
    config_file = download_file(config_url, config_path, timeout=timeout)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config_errors = validate_config(config)
    if config_errors:
        raise ValueError("Downloaded config does not match the Spanish checkpoint: "
                         + "; ".join(config_errors))

    report = {
        "status": "BASE_FILES_DOWNLOADED_AND_CHECKPOINT_VERIFIED",
        "model": base["checkpoint"],
        "revision": revision,
        "checkpoint": checkpoint,
        "config": config_file,
        "config_sha256_pinned_in_experiment": bool(base.get("config_sha256")),
        "config_hash_next_step": (
            "Compare this observed SHA-256 with the pinned experiment contract; "
            "review it and set base_model.config_sha256 before running preflight."
        ),
        "config_validation": "PASS",
        "training_started": False,
        "source_audio_accessed": False,
        "source_audio_modified": False,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "download_report.json"
    temporary_report = report_path.with_suffix(".json.part")
    temporary_report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary_report, report_path)
    report["report_path"] = str(report_path)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "workspace" / "base" / "melotts_es",
        help="Isolated output directory (default: workspace/base/melotts_es)",
    )
    parser.add_argument("--experiment", type=Path, default=EXPERIMENT)
    parser.add_argument("--timeout", type=int, default=60)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    report = download_pinned_model(args.output_dir, args.experiment, args.timeout)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
