#!/usr/bin/env python3
"""Inspect the local MeloTTS runtime before loading the large model checkpoint.

This command is read-only: it imports dependencies, checks the pinned API
surface and reports available compute devices. It does not download weights,
open recordings, synthesize audio, or train.
"""
from __future__ import annotations

import argparse
import importlib
import inspect
import json
import platform
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUNTIME_REVISION = "209145371cff8fc3bd60d7be902ea69cbdb7965a"


def inspect_runtime(expected_revision: str = DEFAULT_RUNTIME_REVISION) -> dict[str, Any]:
    report: dict[str, Any] = {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "expected_upstream_revision": expected_revision,
        "checks": {},
        "training_started": False,
        "checkpoint_loaded": False,
        "source_recordings_accessed": False,
    }
    errors: list[str] = []

    try:
        import torch
        report["torch"] = {
            "version": torch.__version__,
            "cuda_available": bool(torch.cuda.is_available()),
            "cuda_version": torch.version.cuda,
            "mps_available": bool(
                hasattr(torch.backends, "mps") and torch.backends.mps.is_available()
            ),
            "cpu_threads": torch.get_num_threads(),
        }
        report["checks"]["torch_import"] = "PASS"
    except Exception as exc:
        report["checks"]["torch_import"] = f"FAIL: {type(exc).__name__}: {exc}"
        errors.append("PyTorch could not be imported.")

    try:
        api = importlib.import_module("melo.api")
        tts_class = getattr(api, "TTS")
        signature = inspect.signature(tts_class.__init__)
        required_parameters = {
            "language", "device", "use_hf", "config_path", "ckpt_path"
        }
        missing = required_parameters.difference(signature.parameters)
        if missing:
            raise RuntimeError(
                "TTS constructor is missing expected parameters: "
                + ", ".join(sorted(missing))
            )
        synth_signature = inspect.signature(tts_class.tts_to_file)
        for parameter in ("text", "speaker_id", "output_path", "speed", "quiet"):
            if parameter not in synth_signature.parameters:
                raise RuntimeError(
                    f"TTS.tts_to_file is missing expected parameter: {parameter}"
                )
        report["tts_api"] = {
            "constructor": str(signature),
            "tts_to_file": str(synth_signature),
            "module_path": str(Path(api.__file__).resolve()),
        }
        report["checks"]["tts_api"] = "PASS"
    except RuntimeError as exc:
        report["checks"]["tts_api"] = f"INCOMPATIBLE: {exc}"
        errors.append("The installed MeloTTS API does not match the pinned runtime contract.")
    except Exception as exc:
        report["checks"]["tts_api"] = f"FAIL: {type(exc).__name__}: {exc}"
        errors.append("The MeloTTS API is unavailable.")

    try:
        import soundfile
        report["soundfile"] = getattr(soundfile, "__version__", "unknown")
        report["checks"]["soundfile_import"] = "PASS"
    except Exception as exc:
        report["checks"]["soundfile_import"] = f"FAIL: {type(exc).__name__}: {exc}"
        errors.append("The soundfile dependency is unavailable.")

    report["status"] = "RUNTIME_READY_FOR_BASE_SMOKE_TEST" if not errors else "RUNTIME_NOT_READY"
    report["errors"] = errors
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--expected-revision", default=DEFAULT_RUNTIME_REVISION)
    args = parser.parse_args()
    report = inspect_runtime(args.expected_revision)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        output = args.output.expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "RUNTIME_READY_FOR_BASE_SMOKE_TEST" else 2


if __name__ == "__main__":
    raise SystemExit(main())
