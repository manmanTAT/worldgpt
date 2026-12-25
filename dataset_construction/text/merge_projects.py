"""Combine a textured and white project into one self-contained Blender file.

This conservative merge preserves independent datablocks. It is useful when
mesh or image deduplication would change a rendered scene.
"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np


def camera_track(scene):
    bpy.context.window.scene = scene
    old_frame = scene.frame_current
    rows = []
    for frame in range(1, 82):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        camera = scene.camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
        data = camera.data
        rows.append([v for row in camera.matrix_world for v in row]
                    + [data.lens, data.sensor_width, data.sensor_height,
                       data.shift_x, data.shift_y, data.clip_start, data.clip_end])
    scene.frame_set(old_frame)
    return np.asarray(rows)


def merge(grain, white, output):
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    bpy.ops.wm.open_mainfile(filepath=str(grain), load_ui=False, use_scripts=False)
    if len(bpy.data.scenes) != 1 or bpy.data.libraries:
        raise ValueError("Expected a self-contained single-pass grain project")
    first = bpy.context.scene
    first.name = "GRAIN"
    grain_track = camera_track(first)
    with bpy.data.libraries.load(str(white), link=False) as (source, target):
        if len(source.scenes) != 1:
            raise ValueError("Expected a single-pass white project")
        target.scenes = list(source.scenes)
    second = target.scenes[0]
    second.name = "WHITE"
    white_track = camera_track(second)
    if not np.allclose(grain_track, white_track, atol=1e-6, rtol=0):
        raise ValueError("Grain and white cameras differ")
    bpy.context.window.scene = first
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True, relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(output), load_ui=False, use_scripts=False)
    if set(bpy.data.scenes.keys()) != {"GRAIN", "WHITE"} or bpy.data.libraries:
        raise ValueError("Merged project differs from the expected two-scene structure")
    for name, original in (("GRAIN", grain_track), ("WHITE", white_track)):
        if not np.allclose(camera_track(bpy.data.scenes[name]), original, atol=1e-6, rtol=0):
            raise ValueError(f"Camera changed after reload: {name}")
    external = [image.name for image in bpy.data.images
                if image.source == "FILE" and image.users and not image.packed_file]
    if external:
        raise ValueError(f"Unpacked images: {external[:10]}")
    print(json.dumps({"merged": output.stat().st_size, "frames": 81,
                      "camera_delta": float(np.max(np.abs(grain_track - white_track))),
                      "scenes": ["GRAIN", "WHITE"]}), flush=True)


if __name__ == "__main__":
    merge(*map(Path, sys.argv[sys.argv.index("--") + 1:]))
