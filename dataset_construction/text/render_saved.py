"""Render one pass from a merged text Blender project."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common/tools"))
from blender_paths import remap_loaded_assets

project, track, directory = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=project, load_ui=False, use_scripts=False)
remap_loaded_assets()
if not {"GRAIN", "WHITE"} <= set(bpy.data.scenes.keys()):
    raise ValueError(f"Expected a merged GRAIN/WHITE project: {project}")
scene = bpy.data.scenes.get(track.upper())
if scene is None or scene.camera is None:
    raise ValueError(f"Missing {track} scene or camera in {project}")

preferences = bpy.context.preferences.addons["cycles"].preferences
preferences.compute_device_type = "CUDA"
preferences.get_devices()
for device in preferences.devices:
    device.use = device.type == "CUDA"
if not any(device.use for device in preferences.devices):
    raise RuntimeError("No CUDA device available")
scene.cycles.device = "GPU"
scene.render.resolution_x = 576
scene.render.resolution_y = 320
scene.render.resolution_percentage = 100
scene.render.fps = 16
scene.render.fps_base = 1
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
target = Path(directory)
target.mkdir(parents=True, exist_ok=True)
for frame in range(1, 82):
    scene.frame_set(frame)
    destination = target / f"{frame:04d}.png"
    scene.render.filepath = str(destination)
    bpy.ops.render.render(write_still=True, scene=scene.name)
