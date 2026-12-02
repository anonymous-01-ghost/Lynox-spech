#!/usr/bin/env python3
"""Create and validate a human review sheet for the ten approved source recordings.

The tool operates on manifest metadata only. It never opens, copies, edits, or
uploads source WAV files, and a completed review never grants training consent.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data" / "manifests" / "approved_recordings.json"
COLUMNS = (
    "file",
    "split",
    "sha256",
    "duration_seconds",
    "transcript",
    "auditory_quality",
    "transcript_match",
    "owner_reviewed",
    "review_notes",
)


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read dataset manifest: {path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("recordings"), list):
        raise ValueError("Dataset manifest must be a JSON object with a recordings list.")
    rows = data["recordings"]
    names = [row.get("file") for row in rows if isinstance(row, dict)]
    if len(rows) != 10 or len(names) != 10 or len(set(names)) != 10:
        raise ValueError("The approved manifest must contain exactly ten unique recording rows.")
    for row in rows:
        for field in ("file", "split", "sha256", "duration_seconds", "transcript"):
            if field not in row:
                raise ValueError(f"Manifest recording is missing required field: {field}")
    return data


def create_template(manifest_path: Path, output_path: Path) -> int:
    manifest = load_manifest(manifest_path)
    output = output_path.expanduser()
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite an existing review sheet: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        for row in manifest["recordings"]:
            writer.writerow({
                "file": row["file"],
                "split": row["split"],
                "sha256": row["sha256"],
                "duration_seconds": row["duration_seconds"],
                "transcript": row["transcript"],
                "auditory_quality": "PENDING",
                "transcript_match": "PENDING",
                "owner_reviewed": "NO",
                "review_notes": "",
            })
    print(f"Review template created: {output.resolve()}")
    print("Open the original WAVs separately; this file contains metadata and review fields only.")
    print("No source audio was opened, copied, modified, or uploaded.")
    return 0


def validate_sheet(manifest_path: Path, review_path: Path) -> tuple[dict[str, Any], int]:
    manifest = load_manifest(manifest_path)
    expected = {row["file"]: row for row in manifest["recordings"]}
    errors: list[str] = []

    try:
        with review_path.expanduser().open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames is None or not set(COLUMNS).issubset(reader.fieldnames):
                raise ValueError("Review CSV is missing one or more required columns.")
            rows = list(reader)
    except (OSError, csv.Error, ValueError) as exc:
        return ({
            "review_status": "INVALID",
            "errors": [str(exc)],
            "training_authorized": False,
            "source_audio_modified": False,
        }, 1)

    seen: set[str] = set()
    pending: list[str] = []
    rejected: list[str] = []
    approved_count = 0

    for index, row in enumerate(rows, start=2):
        name = (row.get("file") or "").strip()
        if not name:
            continue
        if name in seen:
            errors.append(f"Row {index}: duplicate recording entry: {name}")
            continue
        seen.add(name)
        if name not in expected:
            errors.append(f"Row {index}: unapproved recording entry: {name}")
            continue

        canonical = expected[name]
        for field in ("split", "sha256", "transcript"):
            if row.get(field, "") != str(canonical[field]):
                errors.append(f"Row {index}: canonical {field} was changed for {name}.")
        try:
            duration = float(row.get("duration_seconds", ""))
        except (TypeError, ValueError):
            duration = None
        if duration != float(canonical["duration_seconds"]):
            errors.append(f"Row {index}: canonical duration was changed for {name}.")

        quality = (row.get("auditory_quality") or "").strip().upper()
        transcript = (row.get("transcript_match") or "").strip().upper()
        owner_reviewed = (row.get("owner_reviewed") or "").strip().upper()

        if quality not in {"PENDING", "APPROVED", "REJECTED"}:
            errors.append(f"Row {index}: auditory_quality must be PENDING, APPROVED, or REJECTED.")
        if transcript not in {"PENDING", "MATCH", "MISMATCH"}:
            errors.append(f"Row {index}: transcript_match must be PENDING, MATCH, or MISMATCH.")
        if owner_reviewed not in {"YES", "NO", ""}:
            errors.append(f"Row {index}: owner_reviewed must be YES or NO.")
        if quality == "REJECTED" or transcript == "MISMATCH":
            rejected.append(name)
        elif quality == "APPROVED" and transcript == "MATCH" and owner_reviewed == "YES":
            approved_count += 1
        else:
            pending.append(name)

    pending.extend(sorted(set(expected) - seen))
    pending = sorted(set(pending))
    rejected = sorted(set(rejected))
    if errors:
        status = "INVALID"
        exit_code = 1
    elif rejected:
        status = "REVIEW_REQUIRED"
        exit_code = 2
    elif approved_count == len(expected) and not pending:
        status = "APPROVED"
        exit_code = 0
    else:
        status = "PENDING"
        exit_code = 2

    report = {
        "dataset_id": manifest.get("dataset_id"),
        "review_status": status,
        "expected_recordings": len(expected),
        "approved_recordings": approved_count,
        "pending_recordings": pending,
        "rejected_recordings": rejected,
        "errors": errors,
        "owner_review_required": True,
        "source_audio_opened_by_tool": False,
        "source_audio_modified": False,
        "source_audio_uploaded": False,
        "training_authorized": False,
    }
    return report, exit_code


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--create-template", type=Path, metavar="CSV")
    mode.add_argument("--validate", type=Path, metavar="CSV")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=None, help="Optional JSON report path for --validate.")
    args = parser.parse_args()

    try:
        if args.create_template:
            if args.output:
                parser.error("--output is only valid with --validate.")
            return create_template(args.manifest, args.create_template)

        report, code = validate_sheet(args.manifest, args.validate)
        rendered = json.dumps(report, ensure_ascii=False, indent=2)
        print(rendered)
        if args.output:
            output = args.output.expanduser()
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(rendered + "\n", encoding="utf-8")
        return code
    except (FileExistsError, ValueError) as exc:
        print(json.dumps({"review_status": "INVALID", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
