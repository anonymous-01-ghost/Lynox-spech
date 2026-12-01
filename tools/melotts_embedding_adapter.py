"""Safe utilities for a persistent MeloTTS speaker-embedding adapter.

This module does not train the model. It configures an already constructed
MeloTTS SynthesizerTrn so only one emb_g row can receive gradients, and exports
that row as a small adapter artifact separate from the base checkpoint.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def configure_embedding_only(
    model: Any,
    source_speaker_id: int,
    target_speaker_id: int,
):
    """Freeze the complete model and expose only target emb_g row to gradients.

    Returns the trainable embedding Parameter and a gradient hook handle.
    The optimizer must receive only the returned Parameter. The hook zeros
    gradients for every row except target_speaker_id.
    """
    import torch

    if not hasattr(model, "emb_g") or not hasattr(model.emb_g, "weight"):
        raise ValueError("Model does not expose MeloTTS SynthesizerTrn.emb_g.weight")

    weight = model.emb_g.weight
    if weight.ndim != 2:
        raise ValueError(f"Expected 2D speaker embedding matrix, got {tuple(weight.shape)}")
    count = int(weight.shape[0])
    if not (0 <= source_speaker_id < count and 0 <= target_speaker_id < count):
        raise ValueError(f"Speaker IDs must be in [0, {count - 1}]")
    if source_speaker_id == target_speaker_id:
        raise ValueError("Source and target speaker IDs must be different")

    with torch.no_grad():
        weight[target_speaker_id].copy_(weight[source_speaker_id])

    for parameter in model.parameters():
        parameter.requires_grad_(False)
    weight.requires_grad_(True)

    mask = torch.zeros_like(weight)
    mask[target_speaker_id] = 1

    def mask_embedding_gradient(gradient):
        return gradient * mask

    hook = weight.register_hook(mask_embedding_gradient)

    trainable = [
        name for name, parameter in model.named_parameters()
        if parameter.requires_grad
    ]
    if trainable != ["emb_g.weight"]:
        hook.remove()
        raise RuntimeError(f"Unexpected trainable parameters: {trainable}")

    return weight, hook



def build_embedding_optimizer(model: Any, learning_rate: float = 1e-3):
    """Create a zero-weight-decay optimizer for the single embedding matrix.

    Gradient masking protects non-target rows; zero weight decay is also
    required so decoupled/ L2 regularization cannot move rows with zero grads.
    """
    import torch

    if learning_rate <= 0:
        raise ValueError("learning_rate must be positive")
    if not hasattr(model, "emb_g") or not hasattr(model.emb_g, "weight"):
        raise ValueError("Model does not expose emb_g.weight")
    parameter = model.emb_g.weight
    if not parameter.requires_grad:
        raise ValueError("Call configure_embedding_only before building optimizer")
    unexpected = [
        name for name, p in model.named_parameters()
        if p.requires_grad and name != "emb_g.weight"
    ]
    if unexpected:
        raise ValueError(f"Unexpected trainable parameters: {unexpected}")
    return torch.optim.Adam([parameter], lr=learning_rate, weight_decay=0.0)

def export_embedding_adapter(
    model: Any,
    target_speaker_id: int,
    output_path: Path,
    base_checkpoint_sha256: str,
    base_config_sha256: str,
    base_revision: str,
    language: str = "ES",
) -> dict:
    """Export only the target speaker vector plus reproducibility metadata."""
    import torch

    if not hasattr(model, "emb_g") or not hasattr(model.emb_g, "weight"):
        raise ValueError("Model does not expose emb_g.weight")
    weight = model.emb_g.weight.detach()
    if not 0 <= target_speaker_id < weight.shape[0]:
        raise ValueError("target_speaker_id is outside embedding table")

    vector = weight[target_speaker_id].cpu().contiguous()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "format": "lynox-speaker-embedding-adapter",
        "base_model": "myshell-ai/MeloTTS-Spanish",
        "base_revision": base_revision,
        "base_checkpoint_sha256": base_checkpoint_sha256,
        "base_config_sha256": base_config_sha256,
        "language": language,
        "speaker_id": int(target_speaker_id),
        "embedding_dimension": int(vector.numel()),
        "embedding": vector,
    }
    torch.save(payload, output_path)
    return {
        "path": str(output_path),
        "speaker_id": int(target_speaker_id),
        "embedding_dimension": int(vector.numel()),
        "base_checkpoint_sha256": base_checkpoint_sha256,
        "base_config_sha256": base_config_sha256,
        "base_revision": base_revision,
        "base_model_weights_included": False,
    }


def load_embedding_adapter(
    model: Any,
    adapter_path: Path,
    expected_base_checkpoint_sha256: str,
    expected_base_config_sha256: str,
    expected_base_revision: str,
) -> int:
    """Load a compatible adapter row into a base model; return speaker ID."""
    import torch

    # weights_only=True prevents arbitrary pickle object loading on supported
    # PyTorch versions; this artifact contains tensors and primitive metadata.
    try:
        payload = torch.load(adapter_path, map_location="cpu", weights_only=True)
    except TypeError:  # compatibility with older PyTorch; use trusted artifacts only
        payload = torch.load(adapter_path, map_location="cpu")

    if payload.get("format") != "lynox-speaker-embedding-adapter":
        raise ValueError("Unrecognized adapter format")
    checks = {
        "base_checkpoint_sha256": expected_base_checkpoint_sha256,
        "base_config_sha256": expected_base_config_sha256,
        "base_revision": expected_base_revision,
    }
    for key, expected in checks.items():
        if payload.get(key) != expected:
            raise ValueError(f"Adapter/base mismatch for {key}")
    if not hasattr(model, "emb_g") or not hasattr(model.emb_g, "weight"):
        raise ValueError("Model does not expose emb_g.weight")

    vector = payload["embedding"]
    weight = model.emb_g.weight
    speaker_id = int(payload["speaker_id"])
    if vector.ndim != 1 or vector.numel() != weight.shape[1]:
        raise ValueError("Adapter embedding shape does not match base model")
    if not 0 <= speaker_id < weight.shape[0]:
        raise ValueError("Adapter speaker ID is outside base embedding table")

    with torch.no_grad():
        weight[speaker_id].copy_(vector.to(device=weight.device, dtype=weight.dtype))
    return speaker_id
