#!/usr/bin/env python3
"""Bind the assigned physical GPU and render the saved Blender scene."""

from __future__ import annotations

import argparse
import ctypes as C
import ctypes.util
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
import traceback
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = Path(os.environ.get("EGODEX_WORK", str(ROOT / "work"))).resolve()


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
        ["nvidia-smi", "--query-gpu=index,uuid", "--format=csv,noheader"],
        text=True,
        timeout=30,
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


def atomic_service_json(path, value):
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    temporary.write_text(json.dumps(value), encoding="utf-8")
    os.replace(temporary, path)


def service_alive(pid, service):
    try:
        command = (Path("/proc") / str(pid) / "cmdline").read_bytes().split(b"\0")
        return (
            os.fsencode(str(Path(__file__).resolve())) in command
            and os.fsencode(str(service)) in command
        )
    except OSError:
        return False


def stop_render_service(pid, service):
    if not service_alive(pid, service):
        return
    os.kill(pid, signal.SIGTERM)
    deadline = time.monotonic() + 10
    while service_alive(pid, service) and time.monotonic() < deadline:
        time.sleep(0.2)
    if service_alive(pid, service):
        os.kill(pid, signal.SIGKILL)


def persistent_render(config, gpu, render_slot, env):
    # The client keeps the stage lock; one persistent Blender serves each slot.
    slot = int(Path(render_slot.name).stem.rsplit("-", 1)[1])
    service = WORK / "server/render_workers" / f"gpu-{gpu}-slot-{slot}"
    service.mkdir(parents=True, exist_ok=True, mode=0o700)
    status_path = service / "status.json"
    source_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    try:
        status = json.loads((service / "launch.json").read_text())
    except (OSError, ValueError):
        status = {}
    pid = status.get("pid", 0)
    if service_alive(pid, service) and status.get("source_hash") != source_hash:
        stop_render_service(pid, service)
    request = service / "request.json"
    if service_alive(pid, service) and request.exists():
        # The slot owner was interrupted before receiving its result.
        stop_render_service(pid, service)
    if not service_alive(pid, service):
        device, gpu_uuid = vulkan_index(gpu)
        print(f"GPU binding: NVIDIA {gpu} ({gpu_uuid}) -> Vulkan {device}", flush=True)
        request.unlink(missing_ok=True)
        daemon_env = env.copy()
        daemon_env.pop("EGODEX_RENDER_SLOT_FD", None)
        daemon_env["EGODEX_RENDER_SOURCE_HASH"] = source_hash
        daemon_env["PYTHONUNBUFFERED"] = "1"
        threads = sys.argv[sys.argv.index("-t") + 1] if "-t" in sys.argv else "4"
        with (service / "service.log").open("a", encoding="utf-8") as log:
            process = subprocess.Popen(
                [
                    str(config.blender),
                    "--gpu-backend",
                    "vulkan",
                    "--gpu-device",
                    str(device),
                    "--gpu-device-no-fallback",
                    "-b",
                    "-t",
                    threads,
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(Path(__file__).resolve()),
                    "--",
                    "--serve",
                    str(service),
                ],
                cwd=ROOT,
                env=daemon_env,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        pid = process.pid
        atomic_service_json(
            service / "launch.json", {"pid": pid, "source_hash": source_hash}
        )
    deadline = time.monotonic() + 1200
    while True:
        try:
            status = json.loads(status_path.read_text())
        except (OSError, ValueError):
            status = {}
        if status.get("pid") == pid and status.get("ready"):
            break
        if not service_alive(pid, service):
            raise RuntimeError(
                f"Blender service exited during startup: {service / 'service.log'}"
            )
        if time.monotonic() >= deadline:
            stop_render_service(pid, service)
            raise TimeoutError("Blender service startup exceeded 20 minutes")
        time.sleep(0.5)
    token = uuid.uuid4().hex
    result_path = service / (token + ".result.json")
    log_path = service / (token + ".log")
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    atomic_service_json(
        request, {"token": token, "client_pid": os.getpid(), "arguments": arguments}
    )
    offset = 0
    deadline = time.monotonic() + 10800
    try:
        while True:
            if log_path.exists():
                with log_path.open("rb") as log:
                    log.seek(offset)
                    output = log.read()
                    offset += len(output)
                if output:
                    sys.stdout.write(output.decode("utf-8", errors="replace"))
                    sys.stdout.flush()
            if result_path.exists():
                if log_path.exists():
                    with log_path.open("rb") as log:
                        log.seek(offset)
                        final_output = log.read()
                    if final_output:
                        sys.stdout.write(final_output.decode("utf-8", errors="replace"))
                        sys.stdout.flush()
                result = json.loads(result_path.read_text())
                if not result["success"]:
                    raise RuntimeError(result["error"])
                print(
                    f"Persistent Blender job completed in {result['seconds']:.1f}s",
                    flush=True,
                )
                return
            if not service_alive(pid, service):
                raise RuntimeError("Blender service exited before completing its job")
            if time.monotonic() >= deadline:
                stop_render_service(pid, service)
                raise TimeoutError("Persistent Blender job exceeded 3 hours")
            time.sleep(0.5)
    finally:
        result_path.unlink(missing_ok=True)
        log_path.unlink(missing_ok=True)


def serve_blender(service):
    import bpy  # Initialize once and keep the Vulkan context for subsequent jobs.

    if bpy.context.window is None:
        raise RuntimeError("Blender background window is unavailable")
    status_path = service / "status.json"
    atomic_service_json(
        status_path,
        {
            "pid": os.getpid(),
            "source_hash": os.environ["EGODEX_RENDER_SOURCE_HASH"],
            "ready": True,
        },
    )
    request = service / "request.json"
    idle_since = time.monotonic()
    processed_job = False
    while time.monotonic() - idle_since < 900:
        if not request.exists():
            if processed_job:
                try:
                    pipeline = json.loads(
                        (WORK / "pipeline/status.json").read_text()
                    )
                    if pipeline.get("final_count", 0) >= pipeline.get(
                        "final_count_target", 10000
                    ):
                        break
                except (OSError, ValueError):
                    pass
            time.sleep(0.2)
            continue
        job = json.loads(request.read_text())
        token = job["token"]
        result = {"success": False}
        began = time.monotonic()
        log_path = service / (token + ".log")
        saved = [os.dup(1), os.dup(2)]
        sys.stdout.flush()
        sys.stderr.flush()
        try:
            with log_path.open("w", encoding="utf-8") as log:
                os.dup2(log.fileno(), 1)
                os.dup2(log.fileno(), 2)
                try:
                    render_scene(job["arguments"])
                    result["success"] = True
                except Exception:
                    result["error"] = traceback.format_exc()
                    traceback.print_exc()
                finally:
                    sys.stdout.flush()
                    sys.stderr.flush()
                    C.CDLL(None).fflush(None)
        finally:
            for fd, original in enumerate(saved, 1):
                os.dup2(original, fd)
                os.close(original)
        result["seconds"] = time.monotonic() - began
        # Remove the request before returning the result so the slot can be reused.
        request.unlink(missing_ok=True)
        atomic_service_json(service / (token + ".result.json"), result)
        idle_since = time.monotonic()
        processed_job = True
    print(
        "Persistent Blender stopped after target completion or idle timeout", flush=True
    )


def launch_blender() -> None:
    if sys.version_info < (3, 11):
        python = ROOT / ".venv/bin/python"
        if not python.exists():
            raise SystemExit(
                "Activate the Python 3.11 Conda environment before running Blender"
            )
        os.execv(
            str(python),
            [str(python), str(Path(__file__).resolve()), "--launch", *sys.argv[1:]],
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
    limit = int(
        os.environ.get(
            "EGODEX_RENDER_JOBS_PER_GPU", config.generation["render_jobs_per_gpu"]
        )
    )
    print(f"Waiting for a render slot on GPU {gpu}", flush=True)
    render_slot = acquire_gpu_slot("render", limit)
    executable = str(config.blender)
    if not config.blender.is_file():
        raise SystemExit(f"Blender binary not found: {executable}; see README.md")
    if os.environ.get("EGODEX_RENDER_PERSISTENT", "1") != "0":
        try:
            persistent_render(config, gpu, render_slot, env)
        finally:
            render_slot.close()
        return
    os.set_inheritable(render_slot.fileno(), True)
    env["EGODEX_RENDER_SLOT_FD"] = str(render_slot.fileno())
    device, gpu_uuid = vulkan_index(gpu)
    print(f"GPU binding: NVIDIA {gpu} ({gpu_uuid}) -> Vulkan {device}", flush=True)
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


def render_scene(arguments=None):
    import sys
    from pathlib import Path

    import bpy
    import numpy as np

    began = time.monotonic()
    timings = {}

    def timing(stage):
        timings[stage] = time.monotonic() - began
        print(f"Render timing {stage}: {timings[stage]:.2f}s", flush=True)

    p = argparse.ArgumentParser()
    p.add_argument("--name", default="view_lid22_16fps")
    p.add_argument("--source-name", default="scene_lid22_16fps")
    p.add_argument("--animated-output", required=True)
    p.add_argument("--frame-count", type=int, default=81)
    p.add_argument("--frames", default="all", choices=["all"])
    a = p.parse_args(
        arguments if arguments is not None else sys.argv[sys.argv.index("--") + 1 :]
    )
    out = WORK / a.name
    (out / "blender_preview").mkdir(exist_ok=True)
    obs = np.load(WORK / a.source_name / "observations.npz")
    K = obs["K"]
    W, H = (int(obs["width"]), int(obs["height"]))
    frame_count = len(obs["source_frames"]) if a.frame_count is None else a.frame_count
    fps = int(obs["fps"])
    if not 2 <= frame_count <= len(obs["source_frames"]) or fps != 16:
        raise ValueError("Invalid output frame count or fps")

    def clear_scene():
        # Keep the GPU/window context alive while replacing scene data.
        scene = bpy.data.scenes.new("SourceView")
        bpy.context.window.scene = scene
        collections = (
            "objects",
            "meshes",
            "materials",
            "worlds",
            "cameras",
            "actions",
            "collections",
            "shape_keys",
        )
        ids = [item for group in collections for item in getattr(bpy.data, group)]
        ids.extend(item for item in bpy.data.scenes if item != scene)
        bpy.data.batch_remove(ids=ids)
        return scene

    s = clear_scene()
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
    timing("scene_ready")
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
            np.stack(
                [(xx - K[0, 2]) * z / K[0, 0], -(yy - K[1, 2]) * z / K[1, 1], -z], -1
            )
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
        key.points.foreach_set("co", coordinates(frame))
    timing("shape_keys_ready")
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
    bpy.ops.wm.save_as_mainfile(
        filepath=str(Path(a.animated_output).resolve()), compress=True, copy=True
    )
    timing("saved")
    placeholder = clear_scene()
    with bpy.data.libraries.load(
        str(Path(a.animated_output).resolve()), link=False
    ) as (source_data, loaded_data):
        loaded_data.scenes = list(source_data.scenes)
    if len(loaded_data.scenes) != 1:
        raise ValueError("Saved animation must contain exactly one scene")
    s = loaded_data.scenes[0]
    bpy.context.window.scene = s
    bpy.data.scenes.remove(placeholder)
    timing("reloaded")
    obj = next(item for item in s.objects if item.type == "MESH")

    mesh = obj.data
    errors = []
    for frame in frame_list:
        s.frame_set(frame)
        actual = np.empty(W * H * 3, np.float32)
        obj.evaluated_get(
            bpy.context.evaluated_depsgraph_get()
        ).data.vertices.foreach_get("co", actual)
        error = float(np.max(np.abs(actual - coordinates(frame))))
        errors.append(error)
        if error > 0.0001:
            raise ValueError(f"Animation geometry mismatch at {frame}: {error}")
        s.render.filepath = str(out / "blender_preview" / f"{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        if frame in (1, frame_count):
            timing(f"rendered_{frame}")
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
                "timing_seconds": timings,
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
    elif "--serve" in sys.argv:
        serve_blender(Path(sys.argv[sys.argv.index("--serve") + 1]).resolve())
    else:
        render_scene()
