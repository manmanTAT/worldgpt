#!/usr/bin/env python3
"""Paths, environment, model downloads and shared I/O."""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import shutil
import time
import tomllib
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parent
WORK = Path(os.environ.get("EGODEX_WORK", str(ROOT / "work"))).resolve()
OUTPUTS = Path(os.environ.get("EGODEX_OUTPUTS", str(ROOT / "outputs"))).resolve()


# Shared filesystem, image I/O, and hand-joint conventions.


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def write_image(path, image):
    import cv2

    path = Path(path)
    ok, data = cv2.imencode(path.suffix, image)
    if not ok:
        raise IOError(f"Image encoding failed: {path}")
    data.tofile(str(path))


def read_image(path, flags=1):
    import cv2
    import numpy as np

    result = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), flags)
    if result is None:
        raise IOError(f"Image decoding failed: {path}")
    return result


FINGERS = ["Thumb", "IndexFinger", "MiddleFinger", "RingFinger", "LittleFinger"]


def joint_names(side):
    names = [side + "Hand"]
    for finger in FINGERS:
        names += [
            side + finger + s
            for s in ["Knuckle", "IntermediateBase", "IntermediateTip", "Tip"]
        ]
    return names


# Shared timing for new clips; audits also support existing longer candidates.

FRAME_COUNT = 81
FPS = 16
CLIP_SECONDS = FRAME_COUNT / FPS


def label_frame_count(folder):
    names = sorted((p.name for p in Path(folder).glob("*.png")))
    count = len(names)
    if count < 5 or names != [f"{i:04d}.png" for i in range(1, count + 1)]:
        raise ValueError("Incomplete or invalid label frame sequence")
    return count


def review_frames(count):
    if count < 5:
        raise ValueError("At least five frames required")
    return sorted(
        {1 + round((f - 1) * (count - 1) / 159) for f in (1, 41, 81, 121, 153)}
    )


# Portable paths and generation settings shared by the command-line tools.

GENERATION_DEFAULTS: dict[str, Any] = {
    "gpus": "0",
    "threads": 2,
    "workers_per_gpu": 1,
    "model_jobs_per_gpu": 4,
    "render_jobs_per_gpu": 2,
    "max_active": None,
    "gpu_memory_guard": True,
    "gpu_job_reserve_gib": 4.0,
    "gpu_headroom_gib": 4.0,
    "min_free_gib": 60.0,
    "job_reserve_gib": 2.0,
    "job_timeout_hours": 8.0,
    "max_attempts": 3,
    "start": None,
    "end": None,
    "source_cursor": None,
    "queue": None,
    "log_dir": "work/server/task_reports",
}


def resolve_path(value: str, root: Path = ROOT) -> Path:
    """Resolve a user path relative to the repository, with environment expansion."""
    path = Path(os.path.expandvars(value)).expanduser()
    return (root / path).resolve() if not path.is_absolute() else path.resolve()


@dataclass(frozen=True)
class Config:
    """Configuration for one repository checkout and its durable batch."""

    root: Path = ROOT
    generated: Path = OUTPUTS
    final: Path = ROOT.parent / "sample"
    blender: Path = ROOT / "tools/blender-5.2.0-linux-x64/blender"
    blender_library_dir: Path = ROOT / "tools/system-libs/usr/lib/x86_64-linux-gnu"
    ffmpeg: str = "ffmpeg"
    final_count_target: int | None = 10000
    generation: dict[str, Any] = field(
        default_factory=lambda: dict(GENERATION_DEFAULTS)
    )

    def launch_arguments(self) -> list[str]:
        """Build native coordinator arguments without selecting a Python environment."""
        args = ["--blender", str(self.root / "render.py"), "--ffmpeg", self.ffmpeg]
        for name, value in self.generation.items():
            if value is None or value is False:
                continue
            flag = "--" + name.replace("_", "-")
            if value is True:
                args.append(flag)
            else:
                if name in ("queue", "log_dir"):
                    value = str(resolve_path(value, self.root))
                args.extend([flag, str(value)])
        return args

    def prepare_outputs(self) -> None:
        """Use a physical raw-output directory."""
        if (
            self.generated == self.final
            or self.generated in self.final.parents
            or self.final in self.generated.parents
        ):
            raise ValueError("Generated and final datasets must not overlap")
        output = OUTPUTS
        if self.generated != output.resolve() or output.is_symlink():
            raise ValueError("Raw outputs must use the configured physical output directory")
        output.mkdir(parents=True, exist_ok=True)


def load_config(path: str | Path | None = None, *, root: Path = ROOT) -> Config:
    """Load explicit, environment, local, or example settings in that order."""
    selected = path or os.environ.get("EGODEX_CONFIG")
    if selected is None:
        local = root / "config.local.toml"
        selected = local if local.exists() else root / "config.toml"
    selected = resolve_path(str(selected), root)
    if not selected.is_file():
        raise FileNotFoundError(f"Configuration not found: {selected}")
    with selected.open("rb") as stream:
        data = tomllib.load(stream)
    unknown_sections = set(data) - {"paths", "generation", "pipeline"}
    if unknown_sections:
        raise ValueError(f"Unknown configuration sections: {sorted(unknown_sections)}")
    paths = data.get("paths", {})
    allowed_paths = {"generated", "final", "blender", "blender_library_dir", "ffmpeg"}
    if set(paths) - allowed_paths:
        raise ValueError(f"Unknown path settings: {sorted(set(paths) - allowed_paths)}")
    overrides = data.get("generation", {})
    if set(overrides) - set(GENERATION_DEFAULTS):
        raise ValueError(
            f"Unknown generation settings: {sorted(set(overrides) - set(GENERATION_DEFAULTS))}"
        )
    generation = GENERATION_DEFAULTS | overrides
    gpus = generation["gpus"]
    if gpus == "auto":
        import subprocess

        output = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=index", "--format=csv,noheader,nounits"],
            text=True,
            timeout=30,
        )
        gpus = ",".join(line.strip() for line in output.splitlines() if line.strip())
    if isinstance(gpus, list):
        gpus = ",".join(map(str, gpus))
    if not isinstance(gpus, str) or not gpus.strip():
        raise ValueError(
            "generation.gpus must be a nonempty list or comma-separated string"
        )
    generation["gpus"] = gpus
    for name in (
        "threads",
        "workers_per_gpu",
        "model_jobs_per_gpu",
        "render_jobs_per_gpu",
        "max_active",
        "max_attempts",
        "start",
        "end",
    ):
        value = generation[name]
        if value is not None and (type(value) is not int or value < 1):
            raise ValueError(f"generation.{name} must be a positive integer")
    if generation["source_cursor"] is not None and (
        type(generation["source_cursor"]) is not int or generation["source_cursor"] < 0
    ):
        raise ValueError("generation.source_cursor must be a nonnegative integer")
    if type(generation["gpu_memory_guard"]) is not bool:
        raise ValueError("generation.gpu_memory_guard must be true or false")
    for name in (
        "gpu_job_reserve_gib",
        "gpu_headroom_gib",
        "min_free_gib",
        "job_reserve_gib",
        "job_timeout_hours",
    ):
        value = generation[name]
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"generation.{name} must be a nonnegative number")
    pipeline = data.get("pipeline", {})
    if set(pipeline) - {"final_count_target"}:
        raise ValueError(
            f"Unknown pipeline settings: {sorted(set(pipeline) - {'final_count_target'})}"
        )
    target = pipeline.get("final_count_target", 10000)
    if target is not None and (type(target) is not int or target < 1):
        raise ValueError("pipeline.final_count_target must be a positive integer")
    ffmpeg = paths.get("ffmpeg", "ffmpeg")
    shared_ffmpeg = root.parent / "runtime/python_deps/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2"
    if ffmpeg == "ffmpeg" and os.access(shared_ffmpeg, os.X_OK):
        ffmpeg = str(shared_ffmpeg)
    return Config(
        root=root,
        final_count_target=target,
        generated=resolve_path(paths.get("generated", str(OUTPUTS)), root),
        final=resolve_path(paths.get("final", "../sample"), root),
        blender=resolve_path(paths.get("blender", "tools/blender-5.2.0-linux-x64/blender"), root),
        blender_library_dir=resolve_path(
            paths.get(
                "blender_library_dir",
                os.path.join(os.environ["CONDA_PREFIX"], "lib")
                if os.environ.get("CONDA_PREFIX")
                else "tools/system-libs/usr/lib/x86_64-linux-gnu",
            ),
            root,
        ),
        ffmpeg=ffmpeg,
        generation=generation,
    )


def acquire_gpu_slot(stage: str, limit: int):
    """Bound GPU context contention independently of download/preparation workers."""
    import fcntl

    if stage not in {"model", "render"} or type(limit) is not int or limit < 1:
        raise ValueError("Invalid GPU stage concurrency limit")
    gpu = os.environ.get("CUDA_VISIBLE_DEVICES", "")
    if not gpu.isdigit():
        raise ValueError("Expected one physical GPU for stage admission")
    directory = WORK / "server/gpu_slots"
    directory.mkdir(parents=True, exist_ok=True)
    while True:
        for index in range(limit):
            stream = (directory / f"{stage}-gpu-{gpu}-{index}.lock").open("a+")
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                stream.close()
                continue
            stream.seek(0)
            stream.truncate()
            stream.write(json.dumps({"pid": os.getpid(), "gpu": gpu, "stage": stage,
                                     "slot": index, "started": time.time()}))
            stream.flush()
            print(f"GPU {gpu}: {stage} slot {index + 1}/{limit}", flush=True)
            return stream
        time.sleep(1)


# Download models and the exact upstream source files used in production.

MODELS = {
    "depth_anything_v2_vitl.pth": "https://huggingface.co/depth-anything/Depth-Anything-V2-Large/resolve/main/depth_anything_v2_vitl.pth",
    "sam2.1_hiera_tiny.pt": "https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_tiny.pt",
    "hand_landmarker.task": "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
    "handseg_deeplab/checkpoint.ckpt": "https://drive.google.com/uc?export=download&id=1w7dztGAsPHD_fl_Kv_a8qHL4eW92rlQg",
}
HANDSEG_SHA256 = "53faaed054fd65018d42eec2d8999d9443d44da19f8d3a049a653902fe5b463f"

SOURCE_REPOSITORIES = {
    "depth_anything_v2_repo": (
        "DepthAnything/Depth-Anything-V2",
        "a561b849ebae10a6f5ef49e26c83cbbcd36c71bf",
    ),
    "sam2_repo": ("facebookresearch/sam2", "2b90b9f5ceec907a1c18123530e92e794ad901a4"),
}

SOURCE_FILES = {
    "depth_anything_v2_repo/LICENSE": "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    "depth_anything_v2_repo/depth_anything_v2/dinov2.py": "d22df8d0da44c8525ebed898fd9c33b3acfcda919a84d577cc2a08bfd3d50ac1",
    "depth_anything_v2_repo/depth_anything_v2/dinov2_layers/__init__.py": "e3c28c7b775165b6844000eb69f44d104d6c3803ac7da5d59f6ac3ecfb46d9d8",
    "depth_anything_v2_repo/depth_anything_v2/dinov2_layers/attention.py": "0d2410ce8b8b4499a6b0cdab939ae2bceab8971efd8660d999b0f3088f28cbf7",
    "depth_anything_v2_repo/depth_anything_v2/dinov2_layers/block.py": "093266ea08084c7cce7b8ddd779ecfaaa13055735faa8a7d68b5924f385b395b",
    "depth_anything_v2_repo/depth_anything_v2/dinov2_layers/drop_path.py": "949100aac4d9c19c9d65319dbd362886c5d46a72d7586ba4fd500e9f1d51570c",
    "depth_anything_v2_repo/depth_anything_v2/dinov2_layers/layer_scale.py": "356817b5d1390737128cbcc03a5333fd3060b73beae478772282ccb851d0ef85",
    "depth_anything_v2_repo/depth_anything_v2/dinov2_layers/mlp.py": "c18c5b3f021408597a473bb710070ec3fb3b39f5a2e42e88ae83ced425a608b5",
    "depth_anything_v2_repo/depth_anything_v2/dinov2_layers/patch_embed.py": "b3f82e19926c9cfb63f10136aca5e8a723bde1ad62dae1d04f90d405f9439baf",
    "depth_anything_v2_repo/depth_anything_v2/dinov2_layers/swiglu_ffn.py": "df81d9901240214edc1831ce1b77558dcd6227b29a2f000fc5f546df55d2d09a",
    "depth_anything_v2_repo/depth_anything_v2/dpt.py": "7cc9a29b41d31e1628e5c8b8705e25ae95bc6490f779dbb695297ce2341566f5",
    "depth_anything_v2_repo/depth_anything_v2/util/blocks.py": "351aa24b8af4bef923ebe3bed5e5e8503b08e39bf06ee045d6444a485a2036a8",
    "depth_anything_v2_repo/depth_anything_v2/util/transform.py": "a97df1dbb687457a40c387fdc3482edee7ddc5c142c7d2735ca6235a8ae2885f",
    "sam2_repo/LICENSE": "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    "sam2_repo/LICENSE_cctorch": "687d4f65ffe399358b170e22572564a16689e496f85a79dc5385fccf6bbc9558",
    "sam2_repo/sam2/__init__.py": "b87ca1e95cd54b81766e8c74acf0e937952639529e40d2b4088693286f49419e",
    "sam2_repo/sam2/automatic_mask_generator.py": "66df266dbe14412305ae3398f0ec1bb21b303a93216b102d767e6c4ee5d4c3d7",
    "sam2_repo/sam2/benchmark.py": "9b7a3506b88842ec09031fb7cd0fc1d3fed82e137ce06dbca10495e6c180dda9",
    "sam2_repo/sam2/build_sam.py": "856d64d71e44407401297b551884fb4cd1aba8082de0ff5fc60fac3dd42f094d",
    "sam2_repo/sam2/configs/sam2.1/sam2.1_hiera_b+.yaml": "37d6c56b07a7f8d08baaa314315c60dc3aabe2edc66cd92bac6d1ed50038e788",
    "sam2_repo/sam2/configs/sam2.1/sam2.1_hiera_l.yaml": "1dbd6cb6dfebeaf588c7006ee222c6efbfa9049a7ad472a3cdfb2f5d919e8107",
    "sam2_repo/sam2/configs/sam2.1/sam2.1_hiera_s.yaml": "0f36b91e86e58d06c87e42997166212468b88b98b60e4d816d5e4d4d088b6f55",
    "sam2_repo/sam2/configs/sam2.1/sam2.1_hiera_t.yaml": "f932eac1c6241e910031b2f000a81cd9f8a8d4896e2277ab5ffb721f378b188d",
    "sam2_repo/sam2/configs/sam2.1_training/sam2.1_hiera_b+_MOSE_finetune.yaml": "d96919e157527116c3a80c6ec961151bda98e5eb988ae4dd85be6e7efbd2b51f",
    "sam2_repo/sam2/csrc/connected_components.cu": "926c277e24f40609622bb4ce49912838d1c799e63edcccc1c75e65e701acd497",
    "sam2_repo/sam2/modeling/__init__.py": "34bd8069c54764e7b8d73a78905dbe6467140a2f73170875128f6ca4d8cdd0aa",
    "sam2_repo/sam2/modeling/backbones/__init__.py": "34bd8069c54764e7b8d73a78905dbe6467140a2f73170875128f6ca4d8cdd0aa",
    "sam2_repo/sam2/modeling/backbones/hieradet.py": "03785581ca304d0451ae0df7a08ee0bf1e1dbe66fad285066e6b9ffc0d88d64f",
    "sam2_repo/sam2/modeling/backbones/image_encoder.py": "16eaad232220386f510ca8dfab8655e63699977149a4daf9ce9c6f374e6777a9",
    "sam2_repo/sam2/modeling/backbones/utils.py": "c4a0657db2a92bda2a7ff116cd4017f6b1c59af6408093d8874eb08a0df476ad",
    "sam2_repo/sam2/modeling/memory_attention.py": "07358cb7f58ec3788e88ff4e6415f8a9d628a3963529d6e2c915494a5347c8e2",
    "sam2_repo/sam2/modeling/memory_encoder.py": "73f7089ae5fdacdfcaaf3deca1ca6d9f84d89e7deb9cf97589622a9ef17ba42f",
    "sam2_repo/sam2/modeling/position_encoding.py": "b51404718c0d38f381293c8e5e00a15d129651b7f09b1158002d8974a30967b5",
    "sam2_repo/sam2/modeling/sam/__init__.py": "34bd8069c54764e7b8d73a78905dbe6467140a2f73170875128f6ca4d8cdd0aa",
    "sam2_repo/sam2/modeling/sam/mask_decoder.py": "ca3523c58365574faddf1bfb54f374e4b4beba05127185ea2b17d22b916e099a",
    "sam2_repo/sam2/modeling/sam/prompt_encoder.py": "4965ccb4a4504aa4d7246b2ad66ffeacd2626415c86a261dc1c65ffd8ae1d40d",
    "sam2_repo/sam2/modeling/sam/transformer.py": "cda19052331e775190ce8b1159efcb828a4632d931a6d8bd4d47109f121782f1",
    "sam2_repo/sam2/modeling/sam2_base.py": "69a46b44e8625f509791352bd09beaafe589cd7d872721384e63d37f9fdc6e41",
    "sam2_repo/sam2/modeling/sam2_utils.py": "e35bbf13bc2e544a0272cd3f9539af38a752676ac3cd744be31cd8220afee804",
    "sam2_repo/sam2/sam2_image_predictor.py": "f13e5f9d94e5c8d9d2c3622dab20c8f334c089ef2ee5ea8e199da7d332b029ba",
    "sam2_repo/sam2/sam2_video_predictor.py": "912555920a77f72ded07839efa33fcceecc79f3523abbec783f0be46ee2c55c2",
    "sam2_repo/sam2/sam2_video_predictor_legacy.py": "e0c054112f21bfa63620f2026c8bb2e0f4e284b138d09426a08d39f2e882c3f2",
    "sam2_repo/sam2/utils/__init__.py": "34bd8069c54764e7b8d73a78905dbe6467140a2f73170875128f6ca4d8cdd0aa",
    "sam2_repo/sam2/utils/amg.py": "b7b33090e2af72e04dbb815c8f32aff41a4ed1abf9668f62b59f1bdd640ca5d8",
    "sam2_repo/sam2/utils/misc.py": "01600c01c161cd079d7106fb1d4da845cf91aa31ab2bcecaf8cb151b6d6d20a2",
    "sam2_repo/sam2/utils/transforms.py": "ba3a64f4600c62f209206a6df3b40e3fcf133edae32fad658831bb0c2a6d1146",
}


class DriveDownloadForm(HTMLParser):
    """Read the download confirmation form returned for large public Drive files."""

    def __init__(self):
        super().__init__()
        self.action = None
        self.fields = {}
        self.in_download_form = False

    def handle_starttag(self, tag, attributes):
        values = dict(attributes)
        if tag == "form":
            self.in_download_form = values.get("id") == "download-form"
            if self.in_download_form:
                self.action = values.get("action")
        if tag == "input" and self.in_download_form and values.get("name"):
            self.fields[values["name"]] = values.get("value", "")

    def handle_endtag(self, tag):
        if tag == "form":
            self.in_download_form = False


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download_model_file(
    url: str, destination: Path, *, force: bool = False, sha256: str | None = None
) -> None:
    """Download atomically, handle Drive confirmation, and check pinned file hashes."""
    if destination.is_file() and not force:
        if destination.stat().st_size < 1024:
            raise RuntimeError(f"Incomplete cached model: {destination}")
        if sha256 and file_sha256(destination) != sha256:
            raise RuntimeError(f"Cached file checksum mismatch: {destination}")
        print(f"Using cached file: {destination}", flush=True)
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".part")
    for attempt in range(3):
        try:
            with requests.Session() as session:
                response = session.get(url, stream=True, timeout=(20, 120))
                try:
                    response.raise_for_status()
                    if "text/html" in response.headers.get("Content-Type", ""):
                        if urlparse(url).hostname != "drive.google.com":
                            raise RuntimeError(
                                f"Download returned HTML: {destination.name}"
                            )
                        form = DriveDownloadForm()
                        form.feed(response.text)
                        response.close()
                        if (
                            urlparse(form.action or "").hostname
                            != "drive.usercontent.google.com"
                        ):
                            raise RuntimeError(
                                "Google Drive did not return a valid download form"
                            )
                        response = session.get(
                            form.action,
                            params=form.fields,
                            stream=True,
                            timeout=(20, 120),
                        )
                        response.raise_for_status()
                    if "text/html" in response.headers.get("Content-Type", ""):
                        raise RuntimeError(
                            "Google Drive download failed or exceeded its quota"
                        )
                    digest = hashlib.sha256()
                    written = 0
                    with temporary.open("wb") as stream:
                        for chunk in response.iter_content(1024 * 1024):
                            stream.write(chunk)
                            digest.update(chunk)
                            written += len(chunk)
                    expected = response.headers.get("Content-Length")
                    if written < 1024 or (
                        expected is not None and written != int(expected)
                    ):
                        raise RuntimeError(
                            f"Incomplete download: {destination.name} ({written} bytes)"
                        )
                    if sha256 and digest.hexdigest() != sha256:
                        raise RuntimeError(
                            f"Downloaded file checksum mismatch: {destination.name}"
                        )
                finally:
                    response.close()
            temporary.replace(destination)
            print(
                f"Downloaded {destination.name}: {written / 1024**2:.1f} MiB",
                flush=True,
            )
            return
        except (requests.RequestException, RuntimeError):
            temporary.unlink(missing_ok=True)
            if attempt == 2:
                raise
            time.sleep(attempt + 1)


def download_sources() -> None:
    """Fetch pinned upstream source and licenses; leave verified cached files intact."""

    def fetch(item):
        relative, expected = item
        folder, member = relative.split("/", 1)
        repository, revision = SOURCE_REPOSITORIES[folder]
        destination = ROOT / "work/vendor" / relative
        if destination.is_file() and file_sha256(destination) == expected:
            return
        url = f"https://raw.githubusercontent.com/{repository}/{revision}/{member}"
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(destination.name + ".part")
        for attempt in range(3):
            try:
                response = requests.get(url, timeout=(20, 60))
                response.raise_for_status()
                if hashlib.sha256(response.content).hexdigest() != expected:
                    raise RuntimeError(f"Upstream source checksum mismatch: {relative}")
                temporary.write_bytes(response.content)
                temporary.replace(destination)
                return
            except (requests.RequestException, RuntimeError):
                temporary.unlink(missing_ok=True)
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(fetch, SOURCE_FILES.items()))
    print(
        "Upstream source and license files are ready (pinned and verified).", flush=True
    )


def download_models() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="Replace cached model files"
    )
    args = parser.parse_args()
    download_sources()
    checkpoint = ROOT / "assets/models/handseg_deeplab/checkpoint.ckpt"
    supplied = os.environ.get("HANDSEG_CHECKPOINT")
    if supplied and not checkpoint.is_file():
        source = Path(supplied).expanduser()
        if file_sha256(source) != HANDSEG_SHA256:
            raise RuntimeError(
                "HANDSEG_CHECKPOINT is not the expected author checkpoint"
            )
        checkpoint.parent.mkdir(parents=True, exist_ok=True)
        temporary = checkpoint.with_name(checkpoint.name + ".part")
        shutil.copyfile(source, temporary)
        temporary.replace(checkpoint)
    for name, default_url in MODELS.items():
        is_handseg = name == "handseg_deeplab/checkpoint.ckpt"
        url = (
            os.environ.get("HANDSEG_CHECKPOINT_URL", default_url)
            if is_handseg
            else default_url
        )
        download_model_file(
            url,
            ROOT / "assets/models" / name,
            force=args.force,
            sha256=HANDSEG_SHA256 if is_handseg else None,
        )


if __name__ == "__main__":
    download_models()
