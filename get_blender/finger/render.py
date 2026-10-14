#!/usr/bin/env python3
"""Bind the assigned physical GPU and render the saved Blender scene."""

from __future__ import annotations

import argparse
import ctypes as C
import ctypes.util
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def vulkan_devices():
    library = (
        os.environ.get("EGODEX_VULKAN_LIBRARY")
        or ctypes.util.find_library("vulkan")
        or "libvulkan.so.1"
    )
    lib = C.CDLL(library)

    class App(C.Structure):
        _fields_ = [
            ("sType", C.c_uint32),
            ("pNext", C.c_void_p),
            ("name", C.c_char_p),
            ("version", C.c_uint32),
            ("engine", C.c_char_p),
            ("engineVersion", C.c_uint32),
            ("apiVersion", C.c_uint32),
        ]

    class Info(C.Structure):
        _fields_ = [
            ("sType", C.c_uint32),
            ("pNext", C.c_void_p),
            ("flags", C.c_uint32),
            ("app", C.POINTER(App)),
            ("layerCount", C.c_uint32),
            ("layers", C.c_void_p),
            ("extensionCount", C.c_uint32),
            ("extensions", C.c_void_p),
        ]

    class IDs(C.Structure):
        _fields_ = [
            ("sType", C.c_uint32),
            ("pNext", C.c_void_p),
            ("deviceUUID", C.c_ubyte * 16),
            ("driverUUID", C.c_ubyte * 16),
            ("deviceLUID", C.c_ubyte * 8),
            ("deviceNodeMask", C.c_uint32),
            ("deviceLUIDValid", C.c_uint32),
        ]

    lib.vkCreateInstance.argtypes = [C.POINTER(Info), C.c_void_p, C.POINTER(C.c_void_p)]
    lib.vkCreateInstance.restype = C.c_int32
    lib.vkEnumeratePhysicalDevices.argtypes = [
        C.c_void_p,
        C.POINTER(C.c_uint32),
        C.POINTER(C.c_void_p),
    ]
    lib.vkEnumeratePhysicalDevices.restype = C.c_int32
    lib.vkGetPhysicalDeviceProperties2.argtypes = [C.c_void_p, C.c_void_p]
    lib.vkDestroyInstance.argtypes = [C.c_void_p, C.c_void_p]
    app = App(sType=0, name=b"egodex-gpu-map", apiVersion=1 << 22 | 1 << 12)
    info = Info(sType=1, app=C.pointer(app))
    instance = C.c_void_p()

    def check(code):
        if code != 0:
            raise RuntimeError(f"Vulkan enumeration failed: {code}")

    check(lib.vkCreateInstance(C.byref(info), None, C.byref(instance)))
    try:
        count = C.c_uint32()
        check(lib.vkEnumeratePhysicalDevices(instance, C.byref(count), None))
        devices = (C.c_void_p * count.value)()
        check(lib.vkEnumeratePhysicalDevices(instance, C.byref(count), devices))
        result = []
        for index, device in enumerate(devices):
            ids = IDs(sType=1000071004)
            properties = C.create_string_buffer(4096)
            C.c_uint32.from_buffer(properties).value = 1000059001
            C.c_void_p.from_buffer(properties, 8).value = C.addressof(ids)
            lib.vkGetPhysicalDeviceProperties2(device, properties)
            result.append((index, bytes(ids.deviceUUID).hex()))
        return result
    finally:
        lib.vkDestroyInstance(instance, None)


def nvidia_devices():
    output = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=index,uuid", "--format=csv,noheader"], text=True, timeout=30
    )
    return {
        index.strip(): uuid.strip()
        for index, uuid in (line.split(",") for line in output.splitlines())
    }


def vulkan_index(cuda_index):
    uuid = nvidia_devices()[str(cuda_index)]
    target = uuid.removeprefix("GPU-").replace("-", "").lower()
    matches = [index for index, value in vulkan_devices() if value == target]
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one Vulkan device for CUDA GPU {cuda_index} ({uuid}), got {matches}"
        )
    return (matches[0], uuid)


def launch_blender() -> None:
    if sys.version_info < (3, 11):
        python = ROOT / ".venv/bin/python"
        if not python.exists():
            raise SystemExit("Activate the Python 3.11 Conda environment before running Blender")
        os.execv(
            str(python), [str(python), str(Path(__file__).resolve()), "--launch", *sys.argv[1:]]
        )
    sys.path.insert(0, str(ROOT))
    from settings import acquire_gpu_slot, load_config

    config = load_config()
    gpu = os.environ.get("CUDA_VISIBLE_DEVICES", "")
    if not gpu.isdigit():
        raise SystemExit("Expected one numeric CUDA_VISIBLE_DEVICES GPU index")
    env = os.environ.copy()
    libraries = str(config.blender_library_dir)
    if config.blender_library_dir.is_dir() and libraries not in env.get(
        "LD_LIBRARY_PATH", ""
    ).split(":"):
        env["LD_LIBRARY_PATH"] = libraries + (
            ":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else ""
        )
    vulkan_library = config.blender_library_dir / "libvulkan.so.1"
    if vulkan_library.is_file():
        env["EGODEX_VULKAN_LIBRARY"] = str(vulkan_library)
    if any(
        (
            env.get(key) != os.environ.get(key)
            for key in ("LD_LIBRARY_PATH", "EGODEX_VULKAN_LIBRARY")
        )
    ):
        os.execve(
            sys.executable,
            [sys.executable, str(Path(__file__).resolve()), "--launch", *sys.argv[1:]],
            env,
        )
    limit = int(os.environ.get("EGODEX_RENDER_JOBS_PER_GPU", config.generation["render_jobs_per_gpu"]))
    print(f"Waiting for a render slot on GPU {gpu}", flush=True)
    render_slot = acquire_gpu_slot("render", limit)
    os.set_inheritable(render_slot.fileno(), True)
    env["EGODEX_RENDER_SLOT_FD"] = str(render_slot.fileno())
    device, uuid = vulkan_index(gpu)
    print(f"GPU binding: NVIDIA {gpu} ({uuid}) -> Vulkan {device}", flush=True)
    executable = str(config.blender)
    if not config.blender.is_file():
        raise SystemExit(f"Blender binary not found: {executable}; see README.md")
    os.execve(
        executable,
        [
            executable,
            "--gpu-backend",
            "vulkan",
            "--gpu-device",
            str(device),
            "--gpu-device-no-fallback",
            *sys.argv[1:],
        ],
        env,
    )


def render_scene():
    import sys
    from pathlib import Path

    import bpy
    import numpy as np

    p = argparse.ArgumentParser()
    p.add_argument("--name", default="view_lid22_16fps")
    p.add_argument("--source-name", default="scene_lid22_16fps")
    p.add_argument("--animated-output", required=True)
    p.add_argument("--frame-count", type=int, default=81)
    p.add_argument("--frames", default="all", choices=["all"])
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = ROOT / "work" / a.name
    (out / "blender_preview").mkdir(exist_ok=True)
    obs = np.load(ROOT / "work" / a.source_name / "observations.npz")
    K = obs["K"]
    W, H = (int(obs["width"]), int(obs["height"]))
    frame_count = len(obs["source_frames"]) if a.frame_count is None else a.frame_count
    fps = int(obs["fps"])
    if not 2 <= frame_count <= len(obs["source_frames"]) or fps != 16:
        raise ValueError("Invalid output frame count or fps")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 32
    s.render.resolution_x = W
    s.render.resolution_y = H
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    # Intermediate PNGs stay lossless; avoid compression work before video encoding.
    s.render.image_settings.compression = 0
    s.render.fps = fps
    s.frame_start = 1
    s.frame_end = frame_count
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.render.dither_intensity = 0
    s.world = bpy.data.worlds.new("World")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.7, 0.7, 0.7, 1)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 0.5
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    s.camera = camera
    camera.location = (0, 0, 0)
    camera.rotation_euler = (0, 0, 0)
    camera.data.sensor_fit = "HORIZONTAL"
    camera.data.sensor_width = 36
    camera.data.lens = float(K[0, 0]) * 36 / W
    camera.data.shift_x = (W / 2 - K[0, 2]) / W
    camera.data.shift_y = (K[1, 2] - H / 2) / W
    camera.data.clip_start = 0.01
    yy, xx = np.mgrid[:H, :W]
    grid = np.arange(W * H).reshape(H, W)
    q = grid[:-1, :-1].ravel()
    faces = np.stack([q, q + W, q + W + 1, q + 1], 1).astype(np.int32)
    mesh = bpy.data.meshes.new("Source_view_surface")
    mesh.vertices.add(W * H)
    mesh.loops.add(faces.size)
    mesh.polygons.add(len(faces))
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.foreach_set("loop_start", np.arange(len(faces)) * 4)
    mesh.polygons.foreach_set("loop_total", np.full(len(faces), 4))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    obj = bpy.data.objects.new("Estimated_visible_surface_only", mesh)
    s.collection.objects.link(obj)
    obj["representation"] = (
        "2.5D mesh from estimated relative depth. Original camera view only. Not a recovered complete scene."
    )
    obj["appearance"] = (
        "Uniform white material. No source image texture, image plane or desaturated RGB."
    )
    mat = bpy.data.materials.new("Uniform_white")
    mat.use_nodes = True
    n = mat.node_tree.nodes
    links = mat.node_tree.links
    n.clear()
    geometry = n.new("ShaderNodeNewGeometry")
    dot = n.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (-0.35, 0.45, 0.82)
    links.new(geometry.outputs["Normal"], dot.inputs[0])
    scale = n.new("ShaderNodeMath")
    scale.operation = "MULTIPLY_ADD"
    scale.inputs[1].default_value = 0.35
    scale.inputs[2].default_value = 0.4
    links.new(dot.outputs["Value"], scale.inputs[0])
    emission = n.new("ShaderNodeEmission")
    links.new(scale.outputs[0], emission.inputs[0])
    material_output = n.new("ShaderNodeOutputMaterial")
    links.new(emission.outputs[0], material_output.inputs["Surface"])
    mesh.materials.append(mat)
    frame_list = (
        list(range(1, frame_count + 1))
        if a.frames == "all"
        else [int(x) for x in a.frames.split(",")]
    )
    if any((frame < 1 or frame > frame_count for frame in frame_list)):
        raise ValueError("Requested frame outside output range")

    def coordinates(frame):
        d = np.load(out / "depth" / f"{frame:04d}.npy")
        z = 1 / (np.maximum(d, 0.1) / np.median(d) + 0.2)
        return (
            np.stack([(xx - K[0, 2]) * z / K[0, 0], -(yy - K[1, 2]) * z / K[1, 1], -z], -1)
            .astype(np.float32)
            .ravel()
        )

    if frame_list != list(range(1, frame_count + 1)):
        raise ValueError(f"Full animation requires all {frame_count} frames")
    mesh.vertices.foreach_set("co", coordinates(1))
    mesh.update()
    obj.shape_key_add(name="Frame_0001", from_mix=False)
    keys = obj.data.shape_keys
    keys.use_relative = False
    for frame in range(2, frame_count + 1):
        key = obj.shape_key_add(name=f"Frame_{frame:04d}", from_mix=False)
        key.data.foreach_set("co", coordinates(frame))
    for frame, key in enumerate(keys.key_blocks, 1):
        key.interpolation = "KEY_LINEAR"
        keys.eval_time = key.frame
        keys.keyframe_insert(data_path="eval_time", frame=frame)
    for layer in keys.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation = "CONSTANT"
    s.frame_set(1)
    s.render.filepath = "//renders/"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
    s["animation_scope"] = (
        f"{frame_count} embedded source-view depth surfaces, {fps} fps, {frame_count / fps} seconds"
    )
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.animated_output).resolve()), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(Path(a.animated_output).resolve()))
    s = bpy.context.scene
    obj = bpy.data.objects["Estimated_visible_surface_only"]
    mesh = obj.data
    errors = []
    for frame in frame_list:
        s.frame_set(frame)
        actual = np.empty(W * H * 3, np.float32)
        obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices.foreach_get(
            "co", actual
        )
        error = float(np.max(np.abs(actual - coordinates(frame))))
        errors.append(error)
        if error > 0.0001:
            raise ValueError(f"Animation geometry mismatch at {frame}: {error}")
        s.render.filepath = str(out / "blender_preview" / f"{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
    (out / "surface_render.json").write_text(
        json.dumps(
            {
                "frames": frame_list,
                "fps": fps,
                "duration_seconds": frame_count / fps,
                "width": W,
                "height": H,
                "material": "uniform grayscale from geometric normals",
                "rgb_texture_used": False,
                "mesh_vertices": W * H,
                "mesh_faces": len(faces),
                "blend_scope": f"Full standalone animation; reopened and evaluated all {frame_count} frames",
                "max_animation_vertex_error": max(errors, default=0),
                "status": "candidate_requires_review",
            },
            indent=2,
        )
    )
    print("Saved scene reopened and all animation frames rendered", flush=True)


if __name__ == "__main__":
    if "--launch" in sys.argv or Path(sys.argv[0]).name == "blender_gpu.py":
        if "--launch" in sys.argv:
            sys.argv.remove("--launch")
        launch_blender()
    else:
        render_scene()
