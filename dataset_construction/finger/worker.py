#!/usr/bin/env python3
"""Download, prepare, package and publish one source episode."""

from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import io
import json
import os
import random
import subprocess
import sys
import time
import traceback
import zipfile
import zlib
from pathlib import Path
from urllib.parse import urlsplit

import cv2
import h5py
import numpy as np
import requests

from pipeline import atomic_json, verify_committed
from settings import (
    CLIP_SECONDS,
    FRAME_COUNT,
    ROOT,
    WORK,
    OUTPUTS,
    joint_names,
    read_image,
    write_image,
    write_json,
)

# Read only selected members of the official ZIP over HTTP byte ranges.

try:
    import fcntl
except ImportError:
    fcntl = None


def open_source_archive(url):
    """Prefer a completed local ZIP; incomplete downloads keep their own suffix."""
    policy_path = ROOT / "data/source_access.json"
    policy = json.loads(policy_path.read_text(encoding="utf-8-sig")) if policy_path.exists() else {}
    mode = policy.get("mode", "local_preferred")
    if mode not in ("remote", "local_preferred"):
        raise ValueError(f"Unknown source access mode: {mode}")
    local = ROOT / "data/archives" / Path(urlsplit(url).path).name
    if mode == "local_preferred" and local.is_file():
        print(f"Reading local archive: {local}", flush=True)
        return zipfile.ZipFile(local)
    return zipfile.ZipFile(RemoteZipFile(url))


class RemoteZipFile(io.RawIOBase):
    def __init__(self, url):
        self.url, self.pos = (url, 0)
        self.session = requests.Session()
        self.cache = (
            WORK / "cache/source_index" / hashlib.sha256(url.encode()).hexdigest()
            if fcntl
            else None
        )
        self.version = None
        if self.cache:
            self.cache.mkdir(parents=True, exist_ok=True)
            with (self.cache / "metadata.lock").open("a+") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                path = self.cache / "metadata.json"
                try:
                    metadata = json.loads(path.read_text())
                    if time.time() - metadata["fetched_at"] >= 3600 or metadata["size"] <= 0:
                        metadata = None
                except (OSError, ValueError, KeyError, TypeError):
                    metadata = None
                if metadata is None:
                    metadata = self._head()
                    temp = path.with_suffix(".tmp")
                    temp.write_text(json.dumps(metadata))
                    temp.replace(path)
        else:
            metadata = self._head()
        self.size = metadata["size"]
        self.version = hashlib.sha256(json.dumps(metadata, sort_keys=True).encode()).hexdigest()

    def _head(self):
        for attempt in range(5):
            try:
                r = self.session.head(self.url, timeout=45)
                break
            except (requests.ConnectionError, requests.Timeout):
                if attempt == 4:
                    self.session.close()
                    raise
                time.sleep(2 ** (attempt + 1))
        r.raise_for_status()
        return dict(
            size=int(r.headers["Content-Length"]),
            etag=r.headers.get("ETag"),
            modified=r.headers.get("Last-Modified"),
            fetched_at=time.time(),
        )

    def _fetch_range(self, first, last):
        r = self.session.get(self.url, headers={"Range": f"bytes={first}-{last}"}, timeout=60)
        r.raise_for_status()
        expected = f"bytes {first}-{last}/{self.size}"
        if r.status_code != 206 or r.headers.get("Content-Range") != expected:
            raise RuntimeError(f"Range mismatch: {r.headers}")
        if len(r.content) != last - first + 1:
            raise RuntimeError("Short response")
        return r.content

    def _read_range(self, first, last):
        if not self.cache or first < self.size - 64 * 1024 * 1024:
            return self._fetch_range(first, last)
        key = f"{self.version}-{first}-{last}"
        path = self.cache / (key + ".bin")
        with (self.cache / (key + ".lock")).open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if path.is_file() and path.stat().st_size == last - first + 1:
                return path.read_bytes()
            data = self._fetch_range(first, last)
            temp = path.with_suffix(".tmp")
            temp.write_bytes(data)
            temp.replace(path)
            return data

    def close(self):
        if getattr(self, "session", None):
            self.session.close()
        super().close()

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (
            offset if whence == 0 else self.pos + offset if whence == 1 else self.size + offset
        )
        return self.pos

    def read(self, size=-1):
        end = self.size if size < 0 else min(self.pos + size, self.size)
        if end <= self.pos:
            return b""
        chunks = []
        while self.pos < end:
            last = min(end, self.pos + 4 * 1024 * 1024) - 1
            for attempt in range(4):
                try:
                    data = self._read_range(self.pos, last)
                    chunks.append(data)
                    self.pos = last + 1
                    break
                except Exception:
                    if attempt == 3:
                        raise
                    time.sleep(1)
        return b"".join(chunks)


# Choose a continuous source interval by observed RGB hand visibility.


def longest_gap(present):
    longest = run = 0
    for value in present:
        run = 0 if value else run + 1
        longest = max(longest, run)
    return longest


def select_window(episode):
    source = (ROOT / "data/raw" / f"{episode}.mp4").resolve()
    if not source.is_relative_to((ROOT / "data/raw").resolve()):
        raise ValueError("Unsafe source path")
    cap = cv2.VideoCapture(str(source))
    fps = cap.get(cv2.CAP_PROP_FPS)
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if fps <= 0:
        raise ValueError("Invalid source frame rate")
    duration = count / fps
    report = {
        "episode": episode,
        "start_seconds": 0.0,
        "source_start_frame": 0,
        "source_fps": fps,
        "source_frame_count": count,
        "duration_seconds": duration,
        "clip_seconds": CLIP_SECONDS,
        "selection_is_quality_certificate": False,
    }
    if duration < CLIP_SECONDS + 0.5:
        cap.release()
        report["method"] = "source_start_zero_no_meaningful_window_choice"
        return report
    import mediapipe as mp

    scan_end = min(count, int(fps * 60))
    indices = np.unique(np.rint(np.arange(0, scan_end / fps, 0.25) * fps).astype(int))
    indices = indices[indices < scan_end]
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(
            model_asset_buffer=(ROOT / "assets/models/hand_landmarker.task").read_bytes()
        ),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    observations = []
    scan_pos = 0
    with mp.tasks.vision.HandLandmarker.create_from_options(options) as detector:
        for index in range(int(indices[-1]) + 1):
            if not cap.grab():
                raise ValueError("Source ended during visibility scan")
            if index != indices[scan_pos]:
                continue
            ok, image = cap.retrieve()
            if not ok:
                raise ValueError("Source decode failed")
            h, w = image.shape[:2]
            image = cv2.resize(image, (960, round(h * 960 / w)))
            found = detector.detect_for_video(
                mp.Image(
                    image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                ),
                round(index / fps * 1000),
            )
            areas = []
            for hand in found.hand_landmarks:
                points = np.array([[p.x, p.y] for p in hand], np.float32)
                core = points[[0, 5, 9, 13, 17]]
                if ((core < 0.005) | (core > 0.995)).any():
                    continue
                areas.append(float(cv2.contourArea(cv2.convexHull(points))))
            observations.append(
                {"source_frame": int(index), "hands": len(areas), "area_fraction": sum(areas)}
            )
            scan_pos += 1
            if scan_pos == len(indices):
                break
    cap.release()
    last_start = max(0, scan_end - int(np.ceil(fps * CLIP_SECONDS)))
    starts = sorted(set(range(0, last_start + 1, max(1, round(fps * 0.5)))) | {last_start})
    candidates = []
    for start in starts:
        samples = [
            o for o in observations if start <= o["source_frame"] < start + fps * CLIP_SECONDS
        ]
        visible = np.array([o["hands"] > 0 for o in samples])
        both = np.array([o["hands"] >= 2 for o in samples])
        score = [
            round(float(visible.mean()), 6),
            -longest_gap(visible),
            round(float(both.mean()), 6),
            round(float(np.mean([np.log1p(o["area_fraction"] * 100) for o in samples])), 6),
        ]
        candidates.append(
            {
                "source_start_frame": start,
                "start_seconds": start / fps,
                "score": score,
                "sample_count": len(samples),
            }
        )
    selected = max(candidates, key=lambda item: (*item["score"], -item["source_start_frame"]))
    report.update(
        start_seconds=selected["start_seconds"],
        source_start_frame=selected["source_start_frame"],
        method="RGB_hand_visibility_4fps_first_60_seconds",
        score_order=[
            "any_hand_fraction",
            "negative_longest_gap_samples",
            "two_hands_fraction",
            "mean_log_hand_area",
        ],
        selected_score=selected["score"],
        candidates=candidates,
        observations=observations,
    )
    return report


# Synchronized 81-frame / 16 Hz clip; nearest source frame, never slow or loop.


def prepare_clip(episode, name, start_seconds=0, width=960, frame_count=None):
    out = WORK / name
    out.mkdir(parents=True, exist_ok=True)
    raw = ROOT / "data/raw" / episode
    previous = out / "source_report.json"
    if previous.exists():
        saved = json.loads(previous.read_text())
        if saved["episode"] != episode or saved["source_start_seconds"] != start_seconds:
            raise ValueError("Prepared source identity changed")
        if frame_count is not None and frame_count != saved["frames"]:
            raise ValueError("Prepared frame count changed")
        frame_count = saved["frames"]
    frame_count = FRAME_COUNT if frame_count is None else frame_count
    if type(frame_count) is not int or frame_count < 5:
        raise ValueError("Invalid prepared frame count")
    cap = cv2.VideoCapture(str(raw.with_suffix(".mp4")))
    fps = cap.get(cv2.CAP_PROP_FPS)
    sw = int(cap.get(3))
    sh = int(cap.get(4))
    count = int(cap.get(7))
    if abs(fps - 30) > 0.01:
        raise ValueError("Expected 30 Hz source")
    if (
        not np.isfinite(start_seconds)
        or start_seconds < 0
        or count / fps + 1e-09 < start_seconds + frame_count / 16
    ):
        cap.release()
        raise ValueError(
            f"QUALITY_REVIEW: Need a continuous {frame_count / 16:g} second source segment; no looping/stretching"
        )
    times = start_seconds + np.arange(frame_count) / 16
    indices = np.rint(times * fps).astype(int)
    height = round(sh * width / sw)
    if width % 2 or height % 2:
        raise ValueError("Use an even output size")
    with h5py.File(raw.with_suffix(".hdf5"), "r") as f:
        if len(f["transforms/camera"]) != count:
            raise ValueError("Video / annotation count mismatch")
        camera = f["transforms/camera"][indices]
        inv = np.linalg.inv(camera)
        names = [joint_names(s) for s in ["left", "right"]]
        joints = []
        confidence = []
        for ns in names:
            tf = np.stack([f["transforms/" + k][indices] for k in ns], 1)
            joints.append((inv[:, None] @ tf)[:, :, :3, 3])
            confidence.append(
                np.stack(
                    [
                        f["confidences/" + k][indices]
                        if "confidences/" + k in f
                        else np.full(frame_count, np.nan)
                        for k in ns
                    ],
                    1,
                )
            )
        allnames = list(f["transforms"])
        alltf = np.stack([f["transforms/" + k][indices] for k in allnames], 1)
        K = f["camera/intrinsic"][:].copy()
        K[0] *= width / sw
        K[1] *= height / sh
        desc = str(
            f.attrs.get(
                "llm_description2"
                if str(f.attrs.get("which_llm_description", "1")) == "2"
                else "llm_description",
                "",
            )
        )
    joints = np.stack(joints, 1)
    confidence = np.stack(confidence, 1)
    np.savez_compressed(
        out / "observations.npz",
        joints=joints,
        confidence=confidence,
        K=K,
        camera_to_world=camera,
        source_frames=indices,
        source_times=indices / fps,
        target_times=times,
        fps=16,
        width=width,
        height=height,
        all_names=np.array(allnames),
        all_transforms=alltf,
    )
    for sub in ["reference"]:
        (out / sub).mkdir(exist_ok=True)
    for i, src in enumerate(indices):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(src))
        ok, im = cap.read()
        if not ok:
            raise ValueError("Video decode failed")
        im = cv2.resize(im, (width, height), interpolation=cv2.INTER_AREA)
        write_image(out / "reference" / f"{i + 1:04d}.png", im)
    cap.release()
    report = {
        "episode": episode,
        "description": desc,
        "split": episode.split("/")[0],
        "frames": frame_count,
        "fps": 16,
        "duration_seconds": frame_count / 16,
        "width": width,
        "height": height,
        "source_start_seconds": start_seconds,
        "source_frames": indices.tolist(),
        "max_sampling_time_error_seconds": float(np.max(np.abs(times - indices / fps))),
        "sampling": "same nearest source frame for RGB, camera, joints and confidence; no optical interpolation, looping, time stretching or frame blending",
        "joint_names": names,
    }
    write_json(out / "source_report.json", report)
    print(report)


# Finalize.


def encode_source_video(folder, destination, fps, count, ffmpeg):
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            str(ffmpeg),
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-framerate",
            str(fps),
            "-start_number",
            "1",
            "-i",
            str(folder / "%04d.png"),
            "-frames:v",
            str(count),
            "-c:v",
            "libx264",
            "-threads",
            str(max(1, int(os.environ.get("OMP_NUM_THREADS", "2")))),
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            str(destination),
        ],
        check=True,
    )
    cap = cv2.VideoCapture(str(destination))
    rate = cap.get(cv2.CAP_PROP_FPS)
    n = 0
    size = None
    while True:
        ok, im = cap.read()
        if not ok:
            break
        n += 1
        size = [im.shape[1], im.shape[0]]
    cap.release()
    if n != count or abs(rate - fps) > 0.001:
        raise ValueError(f"Video validation failed: {destination}")
    return {"frames": n, "fps": rate, "size": size}


# Validate and stage one synchronized sample before publishing its outputs.


def package(work, stage, name, frame_count=None):
    obs = np.load(work / "observations.npz")
    source = json.loads((work / "source_report.json").read_text(encoding="utf-8"))
    prepared_count = len(obs["source_frames"])
    fps = int(obs["fps"])
    frame_count = prepared_count if frame_count is None else frame_count
    if type(frame_count) is not int or not 2 <= frame_count <= prepared_count or fps != 16:
        raise ValueError("Invalid output frame count or fps")
    if (
        source["frames"] != prepared_count
        or source["source_frames"] != obs["source_frames"].tolist()
    ):
        raise ValueError("Prepared source metadata mismatch")
    source = {
        **source,
        "frames": frame_count,
        "fps": fps,
        "duration_seconds": frame_count / fps,
        "source_frames": source["source_frames"][:frame_count],
    }
    expected = [f"{i:04d}.png" for i in range(1, frame_count + 1)]
    for sub in ["reference", "labels"]:
        if sorted((p.name for p in (work / sub).glob("*.png"))) != [
            f"{i:04d}.png" for i in range(1, prepared_count + 1)
        ]:
            raise ValueError(f"Incomplete {sub}")
    if sorted((p.name for p in (work / "blender_preview").glob("*.png"))) != expected:
        raise ValueError("Incomplete blender_preview")
    geometry = json.loads((work / "surface_render.json").read_text(encoding="utf-8"))
    if geometry["frames"] != list(range(1, frame_count + 1)) or geometry["fps"] != fps:
        raise ValueError("Render range does not match output")
    maskroot = stage / "mask" / name
    for sub in ["union", "left", "right", "labels"]:
        (maskroot / sub).mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(ROOT / "data/raw" / f"{source['episode']}.mp4"))
    source_index = 0
    source_max_difference = 0
    for i, fn in enumerate(expected):
        wanted = int(obs["source_frames"][i])
        original = None
        while source_index <= wanted:
            ok, original = cap.read()
            if not ok:
                raise ValueError("Independent source decoding failed")
            source_index += 1
        original = cv2.resize(original, (960, 540), interpolation=cv2.INTER_AREA)
        rgb = read_image(work / "reference" / fn)
        diff = int(np.max(np.abs(original.astype(np.int16) - rgb.astype(np.int16))))
        source_max_difference = max(diff, source_max_difference)
        if diff:
            raise ValueError(f"Source correspondence mismatch at {fn}")
        label = read_image(work / "labels" / fn, 0)
        if label.shape != (540, 960) or not set(np.unique(label)).issubset({0, 1, 2}):
            raise ValueError("Invalid hand labels")
        hand = label > 0
        arrays = {
            "union": np.where(hand, 0, 255).astype(np.uint8),
            "left": np.where(label == 1, 255, 0).astype(np.uint8),
            "right": np.where(label == 2, 255, 0).astype(np.uint8),
            "labels": label,
        }
        for sub, pixels in arrays.items():
            write_image(maskroot / sub / fn, pixels)
            if not np.array_equal(read_image(maskroot / sub / fn, 0), pixels):
                raise ValueError("Mask readback mismatch")
    cap.release()
    videos = {}
    for folder, kind in [("reference", "grain"), ("blender_preview", "white")]:
        dest = stage / kind / f"{name}.mp4"
        videos[kind] = encode_source_video(
            work / folder, dest, fps, frame_count, os.environ.get("EGODEX_FFMPEG", "ffmpeg")
        )
        videos[kind]["seconds"] = frame_count / fps
    metadata = {
        "name": name,
        "frames": frame_count,
        "fps": fps,
        "seconds": frame_count / fps,
        "source": source,
        "union_values": {"0": "visible hands", "255": "other"},
        "left_right_values": {"255": "selected visible hand", "0": "other"},
        "labels_values": {"0": "other", "1": "left hand", "2": "right hand"},
        "mask_ground_truth": False,
    }
    write_json(maskroot / "metadata.json", metadata)
    report = {
        "name": name,
        "status": "generated_automatic_checks_passed",
        "visual_review": "pending",
        "standard_reference": "00001",
        "videos": videos,
        "source": source,
        "geometry": geometry,
        "hand_qc": json.loads((work / "quality_gate.json").read_text(encoding="utf-8")),
        "validation": {
            "independent_source_max_pixel_difference": source_max_difference,
            "mask_files_read_back": 4 * frame_count,
            "preprocessing_frames_checked": prepared_count,
            "all_frames_rendered_from_reopened_blend": True,
        },
        "pixel_exact_reconstruction_certified": False,
        "artifacts": {kind: str(OUTPUTS / kind / f"{name}.mp4") for kind in videos},
        "checksums": {},
    }
    report["artifacts"].update(
        blender=str(OUTPUTS / "blender" / f"{name}.blend"),
        mask=str(OUTPUTS / "mask" / name),
    )
    for path in stage.rglob("*"):
        if path.is_file():
            with path.open("rb") as f:
                report["checksums"][path.relative_to(stage).as_posix()] = hashlib.file_digest(
                    f, "sha256"
                ).hexdigest()
    write_json(stage / "metadata" / f"{name}.json", report)
    return report


# pipeline_io

BATCH = WORK / "server"
URL = "https://ml-site.cdn-apple.com/datasets/egodex/part1.zip"


def save(path, data):
    if path == BATCH / "status.json":
        data["updated_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    write_json(temp, data)
    temp.replace(path)


def queue():
    path = BATCH / "queue.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))["episodes"]
    episodes = []
    for part in ("part1", "part2"):
        with open_source_archive(URL.replace("part1.zip", part + ".zip")) as z:
            names = set(z.namelist())
            episodes.extend(sorted(
                n[:-5] for n in names
                if n.startswith(part + "/") and n.endswith(".hdf5") and n[:-5] + ".mp4" in names
            ))
    groups = collections.defaultdict(list)
    for episode in episodes:
        groups[episode.split("/")[-2]].append(episode)
    rng = random.Random(20260924)
    for values in groups.values():
        rng.shuffle(values)
    actions = sorted(groups)
    rng.shuffle(actions)
    balanced = []
    while any(groups.values()):
        for action in actions:
            if groups[action]:
                balanced.append(groups[action].pop())
    save(
        path,
        {
            "urls": [URL, URL.replace("part1.zip", "part2.zip")],
            "split": "train",
            "seed": 20260924,
            "episodes": balanced,
            "selection": "round-robin action categories; one 81-frame / 16 fps segment per episode",
        },
    )
    return balanced


def download(episode):
    records = []
    part = episode.split("/", 1)[0]
    if part not in ("part1", "part2"):
        raise ValueError("Expected a Part 1 or Part 2 episode")
    with open_source_archive(URL.replace("part1.zip", part + ".zip")) as z:
        for ext in [".hdf5", ".mp4"]:
            member = episode + ext
            info = z.getinfo(member)
            dest = (ROOT / "data/raw" / member).resolve()
            if not dest.is_relative_to((ROOT / "data/raw").resolve()):
                raise ValueError("Unsafe source path")
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not (
                dest.is_file()
                and dest.stat().st_size == info.file_size
                and (zlib.crc32(dest.read_bytes()) == info.CRC)
            ):
                print(
                    "Extracting source member",
                    member,
                    round(info.compress_size / 1000000.0, 1),
                    "MB",
                    flush=True,
                )
                data = z.read(member)
                temp = dest.with_suffix(ext + ".part")
                temp.write_bytes(data)
                temp.replace(dest)
            records.append(
                {"member": member, "bytes": info.file_size, "zip_crc32": f"{info.CRC:08x}"}
            )
            if ext == ".hdf5":
                # The source is required to be 30 Hz. Reject too-short annotations
                # before extracting or downloading their much larger RGB video.
                with h5py.File(dest, "r") as annotation:
                    source_frames = len(annotation["transforms/camera"])
                minimum_frames = (FRAME_COUNT * 30 + 15) // 16
                if source_frames < minimum_frames:
                    raise ValueError(
                        f"QUALITY_REVIEW: Need a continuous {CLIP_SECONDS:g} second "
                        "source segment; annotation is too short at 30 Hz; no looping/stretching"
                    )
    return records


def child(command, log, timeout=3600):
    with log.open("w", encoding="utf-8") as f:
        subprocess.run(
            [str(x) for x in command],
            cwd=ROOT,
            stdout=f,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=timeout,
        )


def choose_source_start(work, episode):
    prepared = work / "source_report.json"
    if prepared.exists():
        report = json.loads(prepared.read_text(encoding="utf-8"))
        if report["episode"] != episode:
            raise ValueError("Prepared source mismatch")
        return float(report["source_start_seconds"])
    path = work / "window_selection.json"
    if not path.exists():
        save(path, select_window(episode))
    report = json.loads(path.read_text(encoding="utf-8"))
    if report["episode"] != episode:
        raise ValueError("Window selection source mismatch")
    start = float(report["start_seconds"])
    if not np.isfinite(start) or start < 0:
        raise ValueError("Invalid source interval")
    return start


def cleanup(work):
    if not work.resolve().is_relative_to((BATCH / "candidates").resolve()):
        raise ValueError("Unsafe cleanup")
    for sub in [
        "reference",
        "skeleton",
        "depth",
        "labels",
        "tracking_input",
        "blender_preview",
        "overlay_frames",
        "comparison_frames",
    ]:
        folder = work / sub
        if folder.is_dir():
            for path in folder.iterdir():
                if path.is_file() and path.suffix in [".png", ".jpg", ".npy"]:
                    path.unlink()
            if not any(folder.iterdir()):
                folder.rmdir()


def publish(stage, name):
    manifest = stage / "metadata" / f"{name}.json"
    report = json.loads(manifest.read_text(encoding="utf-8"))
    files = sorted((p for p in stage.rglob("*") if p.is_file() and p != manifest))
    for source in files + [manifest]:
        dest = OUTPUTS / source.relative_to(stage)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            with source.open("rb") as f:
                a = hashlib.file_digest(f, "sha256").hexdigest()
            with dest.open("rb") as f:
                b = hashlib.file_digest(f, "sha256").hexdigest()
            if a != b:
                raise FileExistsError(f"Unrelated output already exists: {dest}")
            source.unlink()
        else:
            source.replace(dest)
    return report


# One isolated episode per process. GPU visibility is set before imports.

WEIGHTS = (
    "depth_anything_v2_vitl.pth",
    "sam2.1_hiera_tiny.pt",
    "hand_landmarker.task",
    "handseg_deeplab/checkpoint.ckpt",
)


def inputs_ready(work, episode):
    """Reuse only fully checked, synchronized inputs from an interrupted job."""
    try:
        source = json.loads((work / "source_report.json").read_text())
        gate = json.loads((work / "quality_gate.json").read_text())
        return (
            source["episode"] == episode
            and source["frames"] == FRAME_COUNT
            and source["fps"] == 16
            and gate["status"] == "automatic_checks_passed"
            and not gate["reasons"]
            and gate["secondary_RGB_coverage"]["requires_review"] is False
            and all(
                (work / folder / f"{frame:04d}{suffix}").is_file()
                for folder, suffix in [("reference", ".png"), ("depth", ".npy"), ("labels", ".png")]
                for frame in range(1, FRAME_COUNT + 1)
            )
        )
    except (OSError, ValueError, KeyError, TypeError):
        return False


def render_ready(work, animated_output):
    """A saved render report is written only after evaluating all 81 frames."""
    try:
        report = json.loads((work / "surface_render.json").read_text())
        error = report["max_animation_vertex_error"]
        return (
            report["frames"] == list(range(1, FRAME_COUNT + 1))
            and report["fps"] == 16
            and report["status"] == "candidate_requires_review"
            and np.isfinite(error)
            and 0 <= error <= 0.0001
            and animated_output.is_file()
            and all(
                (work / "blender_preview" / f"{frame:04d}.png").is_file()
                for frame in range(1, FRAME_COUNT + 1)
            )
        )
    except (OSError, ValueError, KeyError, TypeError):
        return False


def run_job(job, blender, threads):
    name = f"{job['number']:04d}"
    episode = job["episode"]
    work = BATCH / "candidates" / f"{job['episode_idx']:06d}"
    stage = BATCH / "staging" / name
    work.mkdir(parents=True, exist_ok=True)
    stage.mkdir(parents=True, exist_ok=True)
    progress = BATCH / "progress" / f"{name}.json"
    log = None

    def phase(value):
        atomic_json(
            progress,
            {**job, "stage": value, "worker_pid": os.getpid(), "updated": time.time()},
        )

    try:
        phase("verify_previous_commit")
        if verify_committed(ROOT, job):
            return ("accepted", "Recovered published output")
        manifest = stage / "metadata" / f"{name}.json"
        if manifest.exists():
            report = json.loads(manifest.read_text(encoding="utf-8"))
            if report["source"]["episode"] != episode:
                raise ValueError("Staged episode mismatch")
            phase("finish_publication")
            publish(stage, name)
        else:
            phase("download")
            records = download(episode)
            save(work / "download.json", {"files": records})
            phase("source_window_selection")
            log = work / "window_selection.log"
            start = choose_source_start(work, episode)
            phase("prepare")
            log = None
            prepare_clip(episode, str(work.relative_to(WORK)), start_seconds=start)
            phase("depth_and_hands")
            log = work / "inputs.log"
            if inputs_ready(work, episode):
                print("Reusing fully checked depth and hand inputs", flush=True)
            else:
                child(
                    [sys.executable, ROOT / "generate.py", "--work", str(work)],
                    log,
                    timeout=10800,
                )
            phase("blender_animation_and_render")
            log = work / "blender.log"
            (stage / "blender").mkdir(exist_ok=True)
            relative = str(work.relative_to(WORK))
            if render_ready(work, stage / "blender" / f"{name}.blend"):
                print("Reusing fully evaluated 81-frame render", flush=True)
            else:
                child(
                    [
                        sys.executable,
                        blender,
                        "--launch",
                        "-b",
                        "-t",
                        str(max(4, threads)),
                        "--python-exit-code",
                        "1",
                        "--python",
                        ROOT / "render.py",
                        "--",
                        "--name",
                        relative,
                        "--source-name",
                        relative,
                        "--frames",
                        "all",
                        "--frame-count",
                        "81",
                        "--animated-output",
                        stage / "blender" / f"{name}.blend",
                    ],
                    log,
                    timeout=10800,
                )
            phase("packaging_and_validation")
            log = None
            package(work, stage, name, frame_count=81)
            phase("publish")
            publish(stage, name)
        if not verify_committed(ROOT, job):
            raise ValueError("Publication lacks commit manifest")
        phase("complete")
        cleanup(work)
        return ("accepted", "81 frames / 16 fps; automatic checks passed; visual review pending")
    except Exception as exc:
        detail = f"{type(exc).__name__}: {exc}"
        if log is not None and log.exists():
            detail += "\n" + log.read_text(encoding="utf-8", errors="replace")[-6000:]
        if "QUALITY_REVIEW:" in detail or "Need a continuous 10 second" in detail:
            phase("quality_rejected")
            cleanup(work)
            return ("rejected", detail)
        phase("error")
        traceback.print_exc()
        return ("error", detail)


def worker_main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--job", type=Path)
    parser.add_argument("--index", action="store_true")
    parser.add_argument("--blender", default=str(ROOT / "render.py"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    cv2.setNumThreads(max(1, args.threads))
    if args.index:
        print(f"Indexed {len(queue())} source episodes", flush=True)
        return 0
    if args.job is None:
        parser.error("--job or --index required")
    job = json.loads(args.job.read_text(encoding="utf-8"))
    try:
        outcome, detail = run_job(job, args.blender, args.threads)
    except Exception as exc:
        traceback.print_exc()
        outcome, detail = ("error", f"{type(exc).__name__}: {exc}")
    atomic_json(args.job.with_suffix(".result.json"), {**job, "outcome": outcome, "detail": detail})
    return 1 if outcome == "error" else 0


if __name__ == "__main__":
    exit_code = worker_main()
    # The result and outputs are closed before returning. Native OpenCV thread
    # pool shutdown can otherwise hold a finished process for several minutes.
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(exit_code)
