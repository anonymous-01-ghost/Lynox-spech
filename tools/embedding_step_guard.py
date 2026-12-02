"""Assertions for a single safe embedding-only optimizer step.

This is a guard utility, not a trainer. Call it around a real MeloTTS
forward/backward/optimizer step after the model and data gates have passed.
"""
from __future__ import annotations

from typing import Any

import torch


def snapshot_parameters(model: Any) -> dict[str, torch.Tensor]:
    """Clone every named parameter to CPU for immutable-weight verification."""
    return {
        name: parameter.detach().cpu().clone()
        for name, parameter in model.named_parameters()
    }


def assert_embedding_gradients(model: Any, target_speaker_id: int) -> dict:
    """Require finite, non-zero gradients only on the requested embedding row."""
    if not hasattr(model, "emb_g") or not hasattr(model.emb_g, "weight"):
        raise ValueError("Model does not expose emb_g.weight")

    weight = model.emb_g.weight
    if weight.grad is None:
        raise RuntimeError("No gradient reached emb_g.weight")
    if not 0 <= target_speaker_id < weight.shape[0]:
        raise ValueError("Target speaker ID outside embedding table")

    grad = weight.grad.detach()
    if not torch.isfinite(grad).all():
        raise RuntimeError("Embedding gradient contains NaN or infinity")

    # Check forbidden rows first so a gradient routed exclusively to another
    # speaker is reported as leakage, not merely as a missing target gradient.
    other = torch.cat((
        grad[:target_speaker_id].reshape(-1),
        grad[target_speaker_id + 1:].reshape(-1),
    ))
    if other.numel() and torch.count_nonzero(other).item():
        raise RuntimeError("Non-target speaker rows received gradients")

    target = grad[target_speaker_id]
    if not torch.count_nonzero(target).item():
        raise RuntimeError("Target embedding row received an all-zero gradient")

    unexpected = [
        name for name, parameter in model.named_parameters()
        if name != "emb_g.weight" and parameter.grad is not None
        and torch.count_nonzero(parameter.grad.detach()).item()
    ]
    if unexpected:
        raise RuntimeError(f"Frozen parameters received non-zero gradients: {unexpected}")

    return {
        "gradient_finite": True,
        "target_gradient_nonzero": True,
        "non_target_embedding_gradients_zero": True,
        "other_parameter_gradients_zero": True,
        "target_gradient_l2": float(torch.linalg.vector_norm(target).item()),
    }


def assert_only_target_row_changed(
    model: Any,
    before: dict[str, torch.Tensor],
    target_speaker_id: int,
) -> dict:
    """Verify an optimizer step changed no parameter except the target row."""
    after = dict(model.named_parameters())
    if set(before) != set(after):
        raise RuntimeError("Model parameter names changed during the step")

    if "emb_g.weight" not in after:
        raise RuntimeError("Model no longer exposes emb_g.weight")
    embedding = after["emb_g.weight"].detach().cpu()
    previous_embedding = before["emb_g.weight"]
    if embedding.shape != previous_embedding.shape:
        raise RuntimeError("Embedding matrix shape changed")
    if not 0 <= target_speaker_id < embedding.shape[0]:
        raise ValueError("Target speaker ID outside embedding table")

    rows_changed = torch.any(embedding != previous_embedding, dim=1)
    changed_rows = torch.nonzero(rows_changed, as_tuple=False).flatten().tolist()
    unexpected_rows = [row for row in changed_rows if row != target_speaker_id]

    changed_parameters = [
        name for name, parameter in after.items()
        if name != "emb_g.weight"
        and not torch.equal(parameter.detach().cpu(), before[name])
    ]

    # Report forbidden updates before checking that the intended row moved.
    invalid_changes = (
        [f"emb_g.weight[{row}]" for row in unexpected_rows]
        + changed_parameters
    )
    if invalid_changes:
        raise RuntimeError(f"Frozen parameters changed: {invalid_changes}")
    if target_speaker_id not in changed_rows:
        raise RuntimeError("Optimizer step did not update target embedding row")

    changed = [f"emb_g.weight[{target_speaker_id}]"]
    return {
        "only_target_embedding_row_changed": True,
        "changed_parameters": changed,
    }
