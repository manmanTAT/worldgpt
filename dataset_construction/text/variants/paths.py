"""Resource paths for the text generator."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENES = Path(os.environ.get("WORLDGPT_SCENES", ROOT / "text/scene_library"))
ASSETS = Path(os.environ.get("WORLDGPT_STATIC_ASSETS", ROOT / "consistency/static/assets"))
FONTS = SCENES / "fonts"
FFMPEG = os.environ.get("WORLDGPT_FFMPEG", "ffmpeg")
NORMALIZED = Path(os.environ.get("WORLDGPT_TEXT_LIBRARY", ROOT / "text/data/mothers.json"))
