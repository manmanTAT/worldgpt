"""Relocate image and other external paths when opening a historical Blender project."""
import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def asset_mappings():
    """Use the launcher's mapping or the same local settings in standalone Blender."""
    raw = os.environ.get("WORLDGPT_ASSET_REMAP")
    if raw is not None:
        return json.loads(raw)
    local = ROOT / "common/build.local.json"
    if not local.is_file():
        return {}
    config = json.loads(local.read_text(encoding="utf-8"))
    return {old: str(ROOT / new) for old, new in config.get("asset_remap", {}).items()}


def remap_loaded_assets():
    import bpy

    mappings = asset_mappings()
    mappings = sorted(mappings.items(), key=lambda pair: -len(pair[0]))
    changed = 0
    for group in ("libraries", "images", "fonts", "movieclips", "sounds", "volumes", "cache_files"):
        for block in getattr(bpy.data, group, ()):
            if getattr(block, "packed_file", None) or getattr(block, "packed_files", None):
                continue
            original = getattr(block, "filepath", "")
            if not original or original == "<builtin>":
                continue
            absolute = os.path.normpath(bpy.path.abspath(original, library=getattr(block, "library", None)))
            for previous, current in mappings:
                if absolute == previous or absolute.startswith(previous + "/"):
                    updated = current + absolute[len(previous):]
                    if Path(updated).exists():
                        block.filepath = updated
                        changed += 1
                    break
    print(f"Remapped {changed} external asset references", flush=True)
