"""Shared source paths and structural checks; importing this module has no side effects."""
from pathlib import Path
import json
import math
import os
import sys
import shutil

PROJECT = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get('WORLDGPT_TRAIN_ROOT', PROJECT / 'worldgpt_state')).expanduser().resolve()
_python = os.environ.get('WORLDGPT_PYTHON') or sys.executable
PYTHON = Path(shutil.which(_python) or _python).expanduser().absolute()
_VENDOR = Path(__file__).resolve().parent / 'vendor' / 'DiffSynth-Studio'
REPO = Path(os.environ.get('WORLDGPT_DIFFSYNTH', _VENDOR))
DATASET = Path(os.environ.get('WORLDGPT_DATASET', PROJECT / 'train_dataset')).expanduser().resolve()
WORLD_SOURCE = Path(os.environ.get('WORLDGPT_WORLD_SOURCE', DATASET / 'consistency/static/train'))
TEXT_TRAIN = Path(os.environ.get('WORLDGPT_TEXT_SOURCE', DATASET / 'sample_576/train'))
FINGER_TRAIN = Path(os.environ.get('WORLDGPT_FINGER_SOURCE', DATASET / 'finger/sample/train'))
# Keep historical exclusions intact, without applying them to a new source set.
WORLD_FAILURES = ROOT / 'reports/precompute_failed_world_pilot_20261101.json'
FRAME_NAMES = {f'{frame:04d}.png' for frame in range(1, 82)}

def valid_world_name(name):
    return bool(name) and name not in ('.', '..') and Path(name).name == name and not name.startswith(('.', 'text_', 'finger_'))

def world_problem(folder):
    """Return a reason if the native 81-frame A/B source is incomplete.

    This checks input structure, not pixel quality or Blender dependencies.
    Source directories are always read-only.
    """
    folder = Path(folder)
    if not valid_world_name(folder.name) or not folder.is_dir():
        return 'invalid or reserved world directory name'
    try:
        blend = folder / 'geometry/scene.blend'
        if not blend.is_file() or blend.stat().st_size == 0:
            return 'missing or empty geometry/scene.blend'
        for route in 'AB':
            camera = folder / route / f'camera_{route}.json'
            frames = json.loads(camera.read_text())['frames']
            if len(frames) != 81 or [item['frame'] for item in frames] != list(range(1, 82)):
                return f'{route}: camera frames must be 1..81'
            for item in frames:
                for key, rows, cols in [('camera_to_world_blender', 4, 4), ('K', 3, 3)]:
                    value = item[key]
                    if len(value) != rows or any(len(row) != cols for row in value):
                        return f'{route}: invalid {key} shape'
                    if not all(isinstance(v, (int, float)) and math.isfinite(v) for row in value for v in row):
                        return f'{route}: invalid {key} values'
            for kind in ('color', 'white'):
                directory = folder / route / f'render_{route}_{kind}'
                with os.scandir(directory) as entries:
                    found = {entry.name for entry in entries if entry.name in FRAME_NAMES and entry.is_file() and entry.stat().st_size > 0}
                if found != FRAME_NAMES:
                    return f'{route}/{kind}: missing or empty frames ({len(found)}/81)'
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as error:
        return f'{type(error).__name__}: {error}'
    return None

def discover_worlds(source=WORLD_SOURCE, excluded=()):
    source = Path(source)
    if not source.is_dir():
        raise FileNotFoundError(source)
    ready, incomplete = [], {}
    for folder in sorted(source.iterdir()):
        if not folder.is_dir() or folder.name.startswith('.') or folder.name in excluded:
            continue
        reason = world_problem(folder)
        if reason is None:
            ready.append(folder.name)
        else:
            incomplete[folder.name] = reason
    return ready, incomplete
