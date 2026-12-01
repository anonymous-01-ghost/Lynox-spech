# Dataset manifest

`approved_recordings.json` is a metadata-only snapshot of the ten source WAVs in the original `LYKENOX-Voice-Engine` repository.

- It contains the ten owner-confirmed transcript strings and the documented 6 TRAIN / 4 VAL split.
- It records SHA-256 and technical metadata from the original project's technical inspection.
- It does not contain audio bytes and does not copy the recordings into this repository.
- It deliberately keeps auditory review pending and training/production authorization disabled.

## Verify locally

From the Lynox-spech repository root:

```bash
python tools/validate_dataset_manifest.py /path/to/LYKENOX-Voice-Engine/datasets/lykenox/identity_voice/recording_v2/nuevos_audios
python -m unittest discover -s tests -v
```

The WAV validator checks the actual files against their hashes and PCM metadata. A passing result verifies file integrity only; it does not mean the recordings have been listened to, approved for training, or confirmed to contain one speaker identity.

Never use VAL recordings to update model weights. Keep all ten originals unchanged.
