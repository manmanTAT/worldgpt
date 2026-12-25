"""Resolve the code directory shared by inference and training tests."""
import os
from pathlib import Path


_DEFAULT = Path(__file__).resolve().parent
TRAIN_DIR = Path(os.environ.get("WORLDGPT_TRAIN_CODE", _DEFAULT)).expanduser().resolve()
if not (TRAIN_DIR / "reproduce.py").is_file():
    raise FileNotFoundError(f"Training sources missing at {TRAIN_DIR}. Set WORLDGPT_TRAIN_CODE.")
