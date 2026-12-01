#!/usr/bin/env python3
"""Generate paired base-vs-adapter Spanish TTS samples without reference audio.

This is an inference/evaluation harness only. It does not train, update, or
modify model weights. The base checkpoint and config must be local and pinned.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPERIMENT = ROOT / "experiments" / "melotts_es_speaker_embedding_poc.json"
DEFAULT_PROMPTS = ROOT / "evaluation" / "prompts_es_unseen.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--experiment", type=Path, default=DEFAULT_EXPERIMENT)
    parser.add_argument("--prompts", type=Path, default=DEFAULT_PROMPTS)
    parser.add_argument("--device", default="cpu", choices=("cpu", "cuda", "mps"))
    args = parser.parse_args()

    checkpoint = args.checkpoint.expanduser().resolve()
    config_path = args.config.expanduser().resolve()
    adapter_path = args.adapter.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    if not checkpoint.is_file() or not config_path.is_file() or not adapter_path.is_file():
        parser.error("Checkpoint, config and adapter must all exist locally.")
    if output_dir in {checkpoint.parent, config_path.parent, adapter_path.parent}:
        parser.error("Output directory must not be a model artifact directory.")

    experiment = json.loads(args.experiment.read_text(encoding="utf-8"))
    base = experiment["base_model"]
    if sha256(checkpoint) != base["checkpoint_sha256"]:
        parser.error("Checkpoint SHA-256 differs from the pinned experiment artifact.")
    if base.get("revision") in (None, "", "main"):
        parser.error("Experiment must use an immutable model revision.")

    prompts = json.loads(args.prompts.read_text(encoding="utf-8"))
    rows = prompts.get("prompts", [])
    if not rows or len({row["id"] for row in rows}) != len(rows):
        parser.error("Prompt suite must contain unique prompt IDs.")
    if prompts.get("contains_training_transcripts") is not False:
        parser.error("Evaluation prompts must be declared independent of training transcripts.")

    try:
        import torch
        from melo.api import TTS
    except ImportError as exc:
        raise RuntimeError("Install MeloTTS and its inference dependencies first.") from exc

    from melotts_embedding_adapter import load_embedding_adapter

    tts = TTS(
        language="ES",
        device=args.device,
        use_hf=False,
        config_path=str(config_path),
        ckpt_path=str(checkpoint),
    )
    config_hash = sha256(config_path)
    if not base.get("config_sha256") or config_hash != base["config_sha256"]:
        parser.error("Config SHA-256 is not pinned or differs from the experiment contract.")
    target_id = load_embedding_adapter(
        tts.model,
        adapter_path,
        expected_base_checkpoint_sha256=base["checkpoint_sha256"],
        expected_base_config_sha256=config_hash,
        expected_base_revision=base["revision"],
    )
    source_id = int(base["expected_reference_speaker_id"])
    if target_id == source_id:
        parser.error("Adapter target speaker ID must differ from the base speaker ID.")

    output_dir.mkdir(parents=True, exist_ok=True)
    generated = []
    for row in rows:
        prompt_id = row["id"]
        text = row["text"]
        for label, speaker_id in (("base", source_id), ("adapter", target_id)):
            output_path = output_dir / f"{prompt_id}_{label}.wav"
            tts.tts_to_file(
                text,
                speaker_id,
                str(output_path),
                speed=1.0,
                quiet=True,
            )
            generated.append({
                "prompt_id": prompt_id,
                "variant": label,
                "speaker_id": speaker_id,
                "text": text,
                "file": output_path.name,
                "sha256": sha256(output_path),
            })

    report = {
        "suite_id": prompts["suite_id"],
        "base_model_revision": base["revision"],
        "base_checkpoint_sha256": base["checkpoint_sha256"],
        "base_config_sha256": base["config_sha256"],
        "adapter_sha256": sha256(adapter_path),
        "reference_audio_used": False,
        "training_performed": False,
        "generated_count": len(generated),
        "output_dir": str(output_dir),
        "generated": generated,
        "human_listening_review_required": True,
    }
    (output_dir / "paired_inference_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": "PAIRED_SAMPLES_GENERATED",
        "generated_count": len(generated),
        "reference_audio_used": False,
        "training_performed": False,
        "output_dir": str(output_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
