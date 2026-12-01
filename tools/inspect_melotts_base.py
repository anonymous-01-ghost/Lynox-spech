#!/usr/bin/env python3
"""Inspect a locally downloaded, pinned MeloTTS-Spanish checkpoint.

This is a read-only preflight. It hashes both files, checks the Spanish
checkpoint configuration and inspects emb_g.weight using PyTorch's restricted
weights_only loader. It never changes the model or starts training.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "melotts_es_speaker_embedding_poc.json"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_base_config(config: dict[str, Any]) -> list[str]:
    errors = []
    data = config.get("data", {})
    model = config.get("model", {})
    if data.get("sampling_rate") != 44100:
        errors.append("Expected 44100 Hz model sampling rate.")
    if data.get("n_speakers") != 256:
        errors.append("Expected 256 speaker embedding rows.")
    if data.get("spk2id", {}).get("ES") != 0:
        errors.append("Expected Spanish base speaker mapping ES: 0.")
    if data.get("disable_bert") is not True:
        errors.append("Expected disable_bert=true for this Spanish checkpoint.")
    if model.get("gin_channels") != 256:
        errors.append("Expected gin_channels=256.")
    if model.get("use_spk_conditioned_encoder") is not True:
        errors.append("Expected speaker-conditioned encoder.")
    return errors


def inspect_payload(payload: Any) -> dict:
    if not isinstance(payload, dict) or not isinstance(payload.get("model"), dict):
        raise ValueError("Checkpoint must contain a 'model' state-dict mapping.")
    state = payload["model"]
    key = "emb_g.weight"
    if key not in state:
        raise ValueError(f"Checkpoint state dict does not contain {key}.")
    tensor = state[key]
    shape = tuple(int(v) for v in tensor.shape)
    if len(shape) != 2:
        raise ValueError(f"{key} must be a 2D tensor, got {shape}.")
    return {
        "speaker_embedding_key": key,
        "speaker_embedding_shape": list(shape),
        "speaker_embedding_rows": shape[0],
        "speaker_embedding_dimension": shape[1],
        "state_dict_key_count": len(state),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--experiment", type=Path, default=EXPERIMENT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    checkpoint = args.checkpoint.expanduser().resolve()
    config_path = args.config.expanduser().resolve()
    experiment = json.loads(args.experiment.read_text(encoding="utf-8"))
    base = experiment["base_model"]
    config = json.loads(config_path.read_text(encoding="utf-8"))
    errors = validate_base_config(config)

    checkpoint_hash = file_sha256(checkpoint)
    config_hash = file_sha256(config_path)
    expected_size = base.get("checkpoint_size_bytes")
    if expected_size is not None and checkpoint.stat().st_size != expected_size:
        errors.append("Checkpoint byte size does not match the pinned model artifact.")
    expected_hash = base.get("checkpoint_sha256")
    if expected_hash and checkpoint_hash != expected_hash:
        errors.append("Checkpoint SHA-256 does not match the pinned model artifact.")
    expected_config_hash = base.get("config_sha256")
    if not expected_config_hash:
        errors.append("Config SHA-256 is not pinned yet; copy the observed hash into the experiment config and rerun.")
    elif config_hash != expected_config_hash:
        errors.append("Config SHA-256 does not match the pinned model config.")
    expected_revision = base.get("revision")
    if not expected_revision or expected_revision == "main":
        errors.append("Experiment must pin an immutable model revision.")

    try:
        import torch
    except ImportError as exc:
        raise RuntimeError("Install PyTorch to inspect checkpoint tensor keys.") from exc

    try:
        payload = torch.load(checkpoint, map_location="cpu", weights_only=True)
    except TypeError as exc:
        raise RuntimeError(
            "This inspection requires a PyTorch version supporting weights_only=True."
        ) from exc
    tensor_info = inspect_payload(payload)
    expected_rows = int(base["expected_speaker_capacity"])
    expected_dim = int(config["model"]["gin_channels"])
    if tensor_info["speaker_embedding_rows"] != expected_rows:
        errors.append("Speaker embedding row count does not match experiment contract.")
    if tensor_info["speaker_embedding_dimension"] != expected_dim:
        errors.append("Speaker embedding dimension does not match model config.")

    report = {
        "model": base["checkpoint"],
        "revision": expected_revision,
        "checkpoint_path": str(checkpoint),
        "checkpoint_sha256": checkpoint_hash,
        "checkpoint_size_bytes": checkpoint.stat().st_size,
        "config_path": str(config_path),
        "config_sha256": config_hash,
        "config_matches_pinned_checkpoint": not expected_hash or checkpoint_hash == expected_hash,
        "config_hash_is_pinned": bool(expected_config_hash),
        "config_hash_matches": bool(expected_config_hash) and config_hash == expected_config_hash,
        "tensor_inspection": tensor_info,
        "base_config_errors": errors,
        "status": "PASS" if not errors else "FAIL",
        "read_only": True,
        "training_started": False,
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
