#!/usr/bin/env python3
"""Validate the Lynox-spech adaptation experiment contract.

Default mode validates the experiment design only. --for-training fails closed
until the dataset, human reviews, authorization and pinned model artifacts pass.
This tool never loads, copies, or modifies audio/model files.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read JSON: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def evaluate(
    config_path: Path,
    for_training: bool,
    review_report_path: Path | None = None,
    base_preflight_path: Path | None = None,
) -> tuple[dict, int]:
    config = load_json(config_path)
    manifest_path = (ROOT / config["dataset_manifest"]).resolve()
    manifest = load_json(manifest_path)

    errors: list[str] = []
    blockers: list[str] = []

    rows = manifest.get("recordings", [])
    by_name = {row.get("file"): row for row in rows}
    train_expected = {r["file"] for r in rows if r.get("split") == "TRAIN"}
    val_expected = {r["file"] for r in rows if r.get("split") == "VAL"}
    train_files = config.get("train_files", [])
    val_files = config.get("validation_files", [])

    if len(rows) != 10 or len(by_name) != 10:
        errors.append("Dataset manifest must contain exactly ten unique recordings.")
    if len(train_files) != len(set(train_files)):
        errors.append("Duplicate entries found in train_files.")
    if len(val_files) != len(set(val_files)):
        errors.append("Duplicate entries found in validation_files.")
    if set(train_files) != train_expected:
        errors.append("train_files do not exactly match the frozen TRAIN split.")
    if set(val_files) != val_expected:
        errors.append("validation_files do not exactly match the frozen VAL split.")
    if set(train_files) & set(val_files):
        errors.append("TRAIN and VAL overlap.")
    if set(train_files) | set(val_files) != set(by_name):
        errors.append("Every approved recording must appear exactly once across TRAIN and VAL.")

    calculated_train = round(sum(by_name[n]["duration_seconds"] for n in train_files if n in by_name), 3)
    calculated_val = round(sum(by_name[n]["duration_seconds"] for n in val_files if n in by_name), 3)
    if calculated_train != config.get("train_duration_seconds"):
        errors.append(f"TRAIN duration mismatch: config={config.get('train_duration_seconds')}, manifest={calculated_train}.")
    if calculated_val != config.get("validation_duration_seconds"):
        errors.append(f"VAL duration mismatch: config={config.get('validation_duration_seconds')}, manifest={calculated_val}.")

    adaptation = config.get("adaptation", {})
    if adaptation.get("training_split") != "TRAIN" or adaptation.get("validation_split") != "VAL":
        errors.append("Experiment must train on TRAIN and evaluate on VAL.")
    if adaptation.get("reference_audio_required_at_inference") is not False:
        errors.append("Inference must not require a reference WAV.")
    if adaptation.get("method") != "speaker_embedding_only":
        errors.append("This experiment contract is specifically for speaker_embedding_only.")
    target_speaker_id = adaptation.get("target_speaker_id")
    if adaptation.get("trainable_scope") != [f"emb_g.weight[{target_speaker_id}]"]:
        errors.append("Trainable scope must target only the configured MeloTTS emb_g row.")
    if config.get("status") != "design_only":
        errors.append("Experiment must remain design_only until a separately reviewed run config is created.")

    if manifest.get("training_authorized") is not True or config.get("training_authorized") is not True:
        blockers.append("Training authorization is not granted in both the source manifest and experiment config.")
    if manifest.get("auditory_quality_status") != "APPROVED" or config.get("auditory_review_status") != "APPROVED":
        blockers.append("Human auditory review of all ten recordings is not APPROVED.")
    if config.get("transcript_review_status") != "APPROVED":
        blockers.append("Audio-to-transcript review is not APPROVED.")

    review_report: dict = {}
    if for_training:
        if review_report_path is None:
            blockers.append("A validated human audio-review report path was not supplied.")
        else:
            try:
                review_report = load_json(review_report_path)
            except ValueError as exc:
                blockers.append(f"Human audio-review report is unavailable or invalid: {exc}")
            else:
                if review_report.get("dataset_id") != manifest.get("dataset_id"):
                    blockers.append("Human audio-review report belongs to a different dataset.")
                if review_report.get("review_status") != "APPROVED":
                    blockers.append("Human audio-review report is not APPROVED.")
                if review_report.get("expected_recordings") != len(rows):
                    blockers.append("Human audio-review report does not cover the exact manifest recording count.")
                if review_report.get("approved_recordings") != len(rows):
                    blockers.append("Human audio-review report does not approve all manifest recordings.")
                if review_report.get("pending_recordings") != []:
                    blockers.append("Human audio-review report still contains pending recordings.")
                if review_report.get("rejected_recordings") != []:
                    blockers.append("Human audio-review report contains rejected recordings.")
                if review_report.get("source_audio_modified") is not False:
                    blockers.append("Human audio-review report does not confirm source audio was left unchanged.")
                if review_report.get("source_audio_uploaded") is not False:
                    blockers.append("Human audio-review report does not confirm source audio was not uploaded.")
                if review_report.get("training_authorized") is not False:
                    blockers.append("Human review report must not be used as a training authorization.")
    base = config.get("base_model", {})
    base_preflight: dict = {}
    if for_training:
        if base_preflight_path is None:
            blockers.append("A local base-model inspection report path was not supplied.")
        else:
            try:
                base_preflight = load_json(base_preflight_path)
            except ValueError as exc:
                blockers.append(f"Base-model inspection report is unavailable or invalid: {exc}")
            else:
                if base_preflight.get("status") != "PASS":
                    blockers.append("The local base-model inspection report is not PASS.")
                if base_preflight.get("revision") != base.get("revision"):
                    blockers.append("Base-model inspection report revision does not match the experiment.")
                if base_preflight.get("checkpoint_sha256") != base.get("checkpoint_sha256"):
                    blockers.append("Inspected checkpoint SHA-256 does not match the experiment pin.")
                if base_preflight.get("config_sha256") != base.get("config_sha256"):
                    blockers.append("Inspected config SHA-256 does not match the experiment pin.")
                if base_preflight.get("config_hash_is_pinned") is not True:
                    blockers.append("The inspected model config hash is not pinned in the experiment.")
                if base_preflight.get("config_hash_matches") is not True:
                    blockers.append("The inspected model config hash does not match its experiment pin.")
                if base_preflight.get("config_matches_pinned_checkpoint") is not True:
                    blockers.append("The inspected checkpoint does not match its pinned artifact hash.")
    if not isinstance(base.get("checkpoint_sha256"), str) or not HEX64.fullmatch(base["checkpoint_sha256"]):
        blockers.append("The exact pretrained checkpoint is not pinned by SHA-256.")
    if not isinstance(base.get("config_sha256"), str) or not HEX64.fullmatch(base["config_sha256"]):
        blockers.append("The exact pretrained model config is not pinned by SHA-256.")
    if not base.get("revision") or base.get("revision") == "main":
        blockers.append("The pretrained model revision is not pinned to an immutable commit/revision.")

    report = {
        "experiment_id": config.get("experiment_id"),
        "design_contract": "PASS" if not errors else "FAIL",
        "training_readiness": "READY" if not blockers and not errors else "BLOCKED",
        "train_recordings": len(train_files),
        "validation_recordings": len(val_files),
        "train_duration_seconds": calculated_train,
        "validation_duration_seconds": calculated_val,
        "reference_audio_required_at_inference": adaptation.get("reference_audio_required_at_inference"),
        "errors": errors,
        "training_blockers": blockers,
        "human_audio_review_status": review_report.get("review_status", "NOT_CHECKED"),
        "human_audio_review_approved_recordings": review_report.get("approved_recordings", 0),
        "base_model_preflight_status": base_preflight.get("status", "NOT_CHECKED"),
        "read_only": True,
        "training_started": False,
    }
    if errors:
        return report, 1
    if for_training and blockers:
        return report, 2
    return report, 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "experiments" / "melotts_es_speaker_embedding_poc.json",
    )
    parser.add_argument(
        "--for-training",
        action="store_true",
        help="Require every authorization, review and immutable artifact pin to be complete.",
    )
    parser.add_argument(
        "--audio-review-report",
        type=Path,
        default=ROOT / "workspace" / "audio_review_report.json",
        help="Validated report produced by audio_review_sheet.py (required in --for-training mode).",
    )
    parser.add_argument(
        "--base-preflight-report",
        type=Path,
        default=ROOT / "workspace" / "melotts_base_preflight.json",
        help="Report produced by inspect_melotts_base.py after inspecting local artifacts.",
    )
    args = parser.parse_args()
    try:
        report, code = evaluate(
            args.config,
            args.for_training,
            args.audio_review_report if args.for_training else None,
            args.base_preflight_report if args.for_training else None,
        )
    except (KeyError, ValueError) as exc:
        print(json.dumps({"design_contract": "FAIL", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
