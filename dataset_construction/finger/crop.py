#!/usr/bin/env python3
"""Lossless crop and restartable final-dataset publication."""

from __future__ import annotations

import errno
import fcntl
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import time
from fractions import Fraction
from pathlib import Path

import av
import numpy as np
from PIL import Image

# Crop alignment, bounded tracking, and atomic runtime JSON writes.


def dump(path, obj):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2))
    tmp.replace(path)


def choose_even(value, low, high):
    low = int(low) + int(low) % 2
    high = int(high) - int(high) % 2
    if low > high:
        raise ValueError(f"No chroma-aligned position: {low}..{high}")
    return max(low, min(high, 2 * round(value / 2)))


def smooth_axis(boxes, canvas, size, axis):
    lows = []
    highs = []
    centers = []
    for box in boxes:
        left, right = (box[axis], box[axis + 2])
        low = max(0, right - size)
        high = min(left, canvas - size)
        margin = min(16, (size - (right - left)) // 2)
        comfy_low = max(0, right + margin - size)
        comfy_high = min(left - margin, canvas - size)
        if comfy_low <= comfy_high:
            low, high = (comfy_low, comfy_high)
        lows.append(low)
        highs.append(high)
        centers.append((left + right - size) / 2)
    lo = np.array(lows, dtype=float)
    hi = np.array(highs, dtype=float)
    preferred = np.convolve(np.pad(centers, (4, 4), mode="edge"), np.ones(9) / 9, mode="valid")
    pos = np.clip(preferred, lo, hi)
    for _ in range(100):
        neighbor = np.r_[pos[0], pos[:-1]] + np.r_[pos[1:], pos[-1]]
        pos = np.clip((neighbor + 0.08 * preferred) / 2.08, lo, hi)
    return np.clip(np.rint(pos), lo, hi).astype(int)


# Lossless native YUV420 encoding and pixel verification.

COLOR_FIELDS = ("color_range", "colorspace", "color_primaries", "color_trc")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def video_plane(plane):
    return (
        np.frombuffer(plane, dtype=np.uint8)
        .reshape(plane.height, plane.line_size)[:, : plane.width]
        .copy()
    )


def encode_cropped_video(path, frames, metadata, require_duplicate_last=True):
    temp = path.with_name(path.stem + ".partial.mp4")
    with av.open(str(temp), "w") as c:
        s = c.add_stream("libx264", rate=16)
        s.width = 576
        s.height = 320
        s.pix_fmt = "yuv420p"
        s.codec_context.thread_count = 1
        s.options = {"crf": "0", "preset": "ultrafast", "threads": "1"}
        for k, v in metadata.items():
            setattr(s.codec_context, k, v)
        for i, planes in enumerate(frames):
            f = av.VideoFrame(576, 320, "yuv420p")
            f.pts = i
            f.time_base = Fraction(1, 16)
            f.color_range = metadata["color_range"]
            f.colorspace = metadata["colorspace"]
            for p, a in zip(f.planes, planes):
                if a.shape != (p.height, p.width):
                    raise ValueError("Plane shape mismatch")
                padded = np.zeros((p.height, p.line_size), np.uint8)
                padded[:, : p.width] = a
                p.update(padded.tobytes())
            for packet in s.encode(f):
                c.mux(packet)
        for packet in s.encode():
            c.mux(packet)
    count = 0
    with av.open(str(temp)) as c:
        s = c.streams.video[0]
        s.codec_context.thread_count = 1
        if (s.width, s.height, s.average_rate) != (576, 320, Fraction(16)):
            raise ValueError("Stream mismatch")
        if {k: int(getattr(s.codec_context, k)) for k in COLOR_FIELDS} != metadata:
            raise ValueError("Color metadata changed")
        for count, f in enumerate(c.decode(s), 1):
            if count > 81 or f.format.name != "yuv420p":
                raise ValueError("Frame count or format mismatch")
            if f.pts * f.time_base != Fraction(count - 1, 16):
                raise ValueError("Timestamp mismatch")
            for ch, p in enumerate(f.planes):
                if not np.array_equal(video_plane(p), frames[count - 1][ch]):
                    raise ValueError("Native YUV pixels changed")
    if count != 81:
        raise ValueError("Expected 81 output frames")
    duplicate_last = all((np.array_equal(a, b) for a, b in zip(frames[-1], frames[-2])))
    if require_duplicate_last and (not duplicate_last):
        raise ValueError("Final frame not duplicated")
    temp.replace(path)
    return dict(
        frames=81,
        fps=16,
        width=576,
        height=320,
        pixel_format="yuv420p",
        codec="libx264",
        crf=0,
        source_color_metadata=metadata,
        output_color_metadata=metadata,
        pixel_exact=True,
        native_yuv_planes_pixel_exact=True,
        rgb_conversion=False,
        duplicate_last_frame_exact=duplicate_last,
        sha256=sha256(path),
        bytes=path.stat().st_size,
    )


# Resolution-only native YUV crop of sample_new; preserve every frame and source ID.

CROP_SOURCE = None
CROP_WORK = None
KINDS = ("union", "left", "right", "labels")
CROP_WIDTH, CROP_HEIGHT, FRAME_COUNT = (576, 320, 81)


def stamp(paths):
    return {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for p in paths}


def plan_crop(sid):
    info = {}
    for kind in ("grain", "white"):
        with av.open(str(CROP_SOURCE / kind / (sid + ".mp4"))) as c:
            s = c.streams.video[0]
            assert (s.width, s.height, s.frames, s.average_rate, s.codec_context.format.name) == (
                960,
                540,
                FRAME_COUNT,
                Fraction(16),
                "yuv420p",
            ), (sid, kind, "unexpected source stream")
            info[kind] = dict(width=s.width, height=s.height, frames=s.frames, fps=16)
    for kind in KINDS:
        assert {p.name for p in (CROP_SOURCE / "mask" / sid / kind).iterdir()} == {
            f"{i:04d}.png" for i in range(1, FRAME_COUNT + 1)
        }, (sid, kind, "mask inventory")
    boxes = []
    bad = []
    empty = []
    for i in range(1, FRAME_COUNT + 1):
        with Image.open(CROP_SOURCE / "mask" / sid / "union" / f"{i:04d}.png") as im:
            assert im.mode == "L" and im.size == (960, 540)
            a = np.array(im)
            assert np.isin(a, [0, 255]).all()
        ys, xs = (np.flatnonzero((a == 0).any(1)), np.flatnonzero((a == 0).any(0)))
        b = (
            [int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1]
            if len(xs)
            else boxes[-1][:]
            if boxes
            else [480, 270, 480, 270]
        )
        if not len(xs):
            empty.append(i)
        boxes.append(b)
        if b[2] - b[0] > CROP_WIDTH or b[3] - b[1] > CROP_HEIGHT:
            bad.append(dict(frame=i, bbox=b, width=b[2] - b[0], height=b[3] - b[1]))
    if bad:
        return dict(
            source_id=sid,
            status="excluded",
            reason="single_frame_hand_envelope_exceeds_576x320",
            invalid_frames=bad,
        )
    envelope = [
        min((b[0] for b in boxes)),
        min((b[1] for b in boxes)),
        max((b[2] for b in boxes)),
        max((b[3] for b in boxes)),
    ]
    crops = []
    try:
        try:
            left, top, right, bottom = envelope
            x = choose_even(
                (left + right - CROP_WIDTH) / 2,
                max(0, right - CROP_WIDTH),
                min(left, 960 - CROP_WIDTH),
            )
            y = choose_even(
                (top + bottom - CROP_HEIGHT) / 2,
                max(0, bottom - CROP_HEIGHT),
                min(top, 540 - CROP_HEIGHT),
            )
            crops = [[x, y, x + CROP_WIDTH, y + CROP_HEIGHT] for _ in boxes]
        except ValueError:
            xs = smooth_axis(boxes, 960, CROP_WIDTH, 0)
            ys = smooth_axis(boxes, 540, CROP_HEIGHT, 1)
            for b, x, y in zip(boxes, xs, ys):
                x = choose_even(x, max(0, b[2] - CROP_WIDTH), min(b[0], 960 - CROP_WIDTH))
                y = choose_even(y, max(0, b[3] - CROP_HEIGHT), min(b[1], 540 - CROP_HEIGHT))
                crops.append([x, y, x + CROP_WIDTH, y + CROP_HEIGHT])
    except ValueError as e:
        return dict(
            source_id=sid,
            status="excluded",
            reason="chroma_alignment_cannot_preserve_all_hand_pixels",
            error=str(e),
        )
    for c, b in zip(crops, boxes):
        assert c[0] <= b[0] <= b[2] <= c[2] and c[1] <= b[1] <= b[3] <= c[3]
    return dict(
        source_id=sid,
        status="planned",
        source_info=info,
        frame_crop_xyxy=crops,
        crop_mode="fixed" if len(set(map(tuple, crops))) == 1 else "tracking",
        empty_mask_frames=empty,
        max_crop_step_pixels=max(
            (max(abs(a[0] - b[0]), abs(a[1] - b[1])) for a, b in zip(crops, crops[1:]))
        ),
    )


def crop_video(src, dst, crops):
    frames = []
    with av.open(str(src)) as c:
        s = c.streams.video[0]
        s.codec_context.thread_count = 1
        assert (s.width, s.height, s.average_rate) == (960, 540, Fraction(16))
        meta = {k: int(getattr(s.codec_context, k)) for k in COLOR_FIELDS}
        first = None
        for i, f in enumerate(c.decode(s)):
            assert i < FRAME_COUNT and f.format.name == "yuv420p"
            now = f.pts * f.time_base
            if first is None:
                first = now
            assert now - first == Fraction(i, 16)
            x, y, x1, y1 = crops[i]
            assert x % 2 == y % 2 == 0
            yy, u, v = [video_plane(p) for p in f.planes]
            frames.append(
                [
                    yy[y:y1, x:x1].copy(),
                    u[y // 2 : y1 // 2, x // 2 : x1 // 2].copy(),
                    v[y // 2 : y1 // 2, x // 2 : x1 // 2].copy(),
                ]
            )
    assert len(frames) == FRAME_COUNT
    return encode_cropped_video(dst, frames, meta, require_duplicate_last=False)


def crop_sample(args):
    plan, out_s = args
    out = Path(out_s)
    sid = plan["source_id"]
    started = time.time()
    receipt_path = CROP_WORK / "receipts" / (sid + ".json")
    digest = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    if receipt_path.exists():
        r = json.loads(receipt_path.read_text())
        assert r["plan_digest"] == digest and r["output"] == str(out)
        for k in ("grain", "white"):
            assert sha256(out / k / (sid + ".mp4")) == r["videos"][k]["sha256"]
        h = hashlib.sha256()
        for k in KINDS:
            for i in range(1, FRAME_COUNT + 1):
                name = f"{i:04d}.png"
                h.update((k + "/" + name).encode())
                h.update((out / "mask" / sid / k / name).read_bytes())
        assert h.hexdigest() == r["masks_sha256"]
        return dict(source_id=sid, status="already_verified", seconds=0)
    dests = [out / k / (sid + ".mp4") for k in ("grain", "white")] + [
        out / "mask" / sid,
        out / "metadata" / (sid + ".json"),
    ]
    assert not any((p.exists() for p in dests)), ("Refuse to overwrite existing sample", sid)
    stage = CROP_WORK / "staging" / sid
    stage.mkdir(parents=True, exist_ok=True)
    inputs = (
        [CROP_SOURCE / k / (sid + ".mp4") for k in ("grain", "white")]
        + [CROP_SOURCE / "metadata" / (sid + ".json"), CROP_SOURCE / "mask" / sid / "metadata.json"]
        + [
            CROP_SOURCE / "mask" / sid / k / f"{i:04d}.png"
            for k in KINDS
            for i in range(1, FRAME_COUNT + 1)
        ]
    )
    before = stamp(inputs)
    video_stats = {}
    for k in ("grain", "white"):
        video_stats[k] = crop_video(
            CROP_SOURCE / k / (sid + ".mp4"), stage / (k + ".mp4"), plan["frame_crop_xyxy"]
        )
    maskhash = hashlib.sha256()
    sourcehash = hashlib.sha256()
    for k in KINDS:
        folder = stage / "mask" / k
        folder.mkdir(parents=True, exist_ok=True)
        for i, box in enumerate(plan["frame_crop_xyxy"], 1):
            name = f"{i:04d}.png"
            src = CROP_SOURCE / "mask" / sid / k / name
            data = src.read_bytes()
            sourcehash.update((k + "/" + name).encode())
            sourcehash.update(data)
            with Image.open(src) as im:
                assert im.mode == "L" and im.size == (960, 540)
                a = np.array(im)
                patch = im.crop(tuple(box))
                pa = np.array(patch)
                assert np.isin(a, [0, 1, 2] if k == "labels" else [0, 255]).all()
                assert int((a == 0).sum() if k == "union" else (a != 0).sum()) == int(
                    (pa == 0).sum() if k == "union" else (pa != 0).sum()
                ), (sid, k, i, "mask pixels clipped")
            target = folder / name
            patch.save(target, compress_level=1)
            with Image.open(target) as im:
                assert np.array_equal(np.array(im), pa)
            maskhash.update((k + "/" + name).encode())
            maskhash.update(target.read_bytes())
    transform = dict(
        width=CROP_WIDTH,
        height=CROP_HEIGHT,
        frames=FRAME_COUNT,
        fps=16,
        seconds=FRAME_COUNT / 16,
        resized=False,
        padded_frames=0,
        split=False,
        crop_mode=plan["crop_mode"],
        frame_crop_xyxy=plan["frame_crop_xyxy"],
        source_frame_indices_zero_based=list(range(FRAME_COUNT)),
        source_dataset=str(CROP_SOURCE),
        source_id=sid,
    )
    mm = json.loads((CROP_SOURCE / "mask" / sid / "metadata.json").read_text())
    mm.update(transform)
    dump(stage / "mask" / "metadata.json", mm)
    meta = json.loads((CROP_SOURCE / "metadata" / (sid + ".json")).read_text())
    outputmeta = dict(
        name=sid,
        status="resolution_crop_verified",
        transform=transform,
        source_metadata_path=str(CROP_SOURCE / "metadata" / (sid + ".json")),
        source_blender_directory=str(CROP_SOURCE / "blender"),
        source=meta.get("source"),
        visual_review=meta.get("visual_review", "pending"),
        videos=video_stats,
    )
    dump(stage / "metadata.json", outputmeta)
    assert stamp(inputs) == before, "Source files changed during processing"
    r = dict(
        source_id=sid,
        status="verified",
        output=str(out),
        plan_digest=digest,
        frames=FRAME_COUNT,
        fps=16,
        width=CROP_WIDTH,
        height=CROP_HEIGHT,
        crop_mode=plan["crop_mode"],
        videos=video_stats,
        masks_sha256=maskhash.hexdigest(),
        source_masks_sha256=sourcehash.hexdigest(),
        source_video_sha256={
            k: sha256(CROP_SOURCE / k / (sid + ".mp4")) for k in ("grain", "white")
        },
        source_files_unchanged=True,
        mask_pixel_exact=True,
        hand_pixel_retention=1.0,
        temporal_processing="none",
        seconds=round(time.time() - started, 2),
    )
    for k in ("grain", "white"):
        (stage / (k + ".mp4")).replace(out / k / (sid + ".mp4"))
    (stage / "mask").replace(out / "mask" / sid)
    (stage / "metadata.json").replace(out / "metadata" / (sid + ".json"))
    stage.rmdir()
    dump(receipt_path, r)
    return dict(source_id=sid, status="verified", seconds=r["seconds"])


def configure_crop(source, run):
    global CROP_SOURCE, CROP_WORK
    CROP_SOURCE = Path(source)
    CROP_WORK = Path(run)


# Restartable, verified append from generated samples to the final dataset.


class Appender:
    def __init__(self, source, output, work, generation_db=None):
        self.source, self.output, self.work = map(
            lambda p: Path(p).resolve(), (source, output, work)
        )
        paths = [self.source, self.output, self.work]
        for i, a in enumerate(paths):
            for b in paths[i + 1 :]:
                if a == b or a in b.parents or b in a.parents:
                    raise ValueError("Source, final output, and work directories must not overlap")
        self.work.mkdir(parents=True, exist_ok=True)
        self.output.mkdir(parents=True, exist_ok=True)
        self.lock = (self.work / "append.lock").open("a+")
        fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.output_lock = (self.output / ".append.lock").open("a+")
        fcntl.flock(self.output_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.db = sqlite3.connect(self.work / "append.sqlite3")
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA temp_store=MEMORY")
        schema = """
            CREATE TABLE IF NOT EXISTS samples(
                source_id TEXT PRIMARY KEY,
                final_id INTEGER,
                state TEXT NOT NULL,
                payload TEXT,
                error TEXT,
                updated REAL NOT NULL,
                dataset_split TEXT NOT NULL DEFAULT 'train',
                UNIQUE(dataset_split, final_id)
            )
        """
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS config(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        self.db.execute(schema)
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(samples)")}
        if "dataset_split" not in columns:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                self.db.execute("ALTER TABLE samples RENAME TO samples_legacy")
                self.db.execute(schema)
                self.db.execute(
                    "INSERT INTO samples(source_id,final_id,state,payload,error,updated) "
                    "SELECT source_id,final_id,state,payload,error,updated FROM samples_legacy"
                )
                self.db.execute("DROP TABLE samples_legacy")
        identity = json.dumps([str(self.source), str(self.output)])
        previous = self.db.execute("SELECT value FROM config WHERE key='paths'").fetchone()
        if previous and previous[0] != identity:
            raise ValueError("Append database belongs to a different dataset")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO config VALUES ('paths',?)", (identity,))
        self.generation_db = Path(generation_db) if generation_db else None
        for kind in ("grain", "white", "mask", "blender"):
            (self.output / kind).mkdir(exist_ok=True)

    def close(self):
        self.db.close()
        self.output_lock.close()
        self.lock.close()

    def row(self, sid):
        return self.db.execute("SELECT * FROM samples WHERE source_id=?", (sid,)).fetchone()

    def update(self, sid, state, payload=None):
        with self.db:
            self.db.execute(
                "UPDATE samples SET state=?,payload=COALESCE(?,payload),error=NULL,updated=? WHERE source_id=?",
                (state, json.dumps(payload) if payload is not None else None, time.time(), sid),
            )

    @staticmethod
    def checked_path(base, relative):
        p = base / relative
        if p.is_symlink() or not p.resolve().is_relative_to(base):
            raise ValueError("Unsafe artifact path: " + str(p))
        return p

    def ready_ids(self):
        if self.generation_db and (not self.generation_db.exists()):
            return []
        ids = {p.stem for p in (self.source / "metadata").glob("*.json") if p.stem.isdigit()}
        if self.generation_db and self.generation_db.exists():
            with sqlite3.connect("file:" + str(self.generation_db) + "?mode=ro", uri=True) as db:
                table = db.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='slots'"
                ).fetchone()
                if table is None:
                    return []
                completed = {
                    int(row[0]) for row in db.execute("SELECT number FROM slots WHERE state='done'")
                }
            ids = {sid for sid in ids if int(sid) in completed}
        for row in self.db.execute("SELECT source_id,state FROM samples"):
            if row["state"] in ("cleaned", "excluded_deleted"):
                ids.discard(row["source_id"])
            else:
                ids.add(row["source_id"])
        return sorted(ids, key=int)

    def source_manifest(self, sid):
        path = self.source / "metadata" / (sid + ".json")
        metadata = json.loads(path.read_text())
        if metadata["name"] != sid:
            raise ValueError("Source manifest identity mismatch")
        checksums = dict(metadata["checksums"])
        required = {f"{k}/{sid}.mp4" for k in ("grain", "white")}
        required |= {f"blender/{sid}.blend", f"mask/{sid}/metadata.json"}
        required |= {f"mask/{sid}/{k}/{i:04d}.png" for k in KINDS for i in range(1, 82)}
        if not required.issubset(checksums):
            raise ValueError("Incomplete generated sample")
        for rel, digest in checksums.items():
            p = self.checked_path(self.source, rel)
            if rel not in required:
                raise ValueError("Unexpected source artifact: " + rel)
            if sha256(p) != digest:
                raise ValueError("Source checksum mismatch: " + rel)
        checksums[f"metadata/{sid}.json"] = sha256(path)
        return (metadata, checksums)

    def allocate(self, sid):
        row = self.row(sid)
        if row["final_id"] is not None:
            return row["final_id"]
        greatest = self.db.execute(
            "SELECT COALESCE(MAX(final_id),0) FROM samples WHERE dataset_split='train'"
        ).fetchone()[0]
        for kind in ("grain", "white", "mask", "blender", "metadata"):
            folder = self.output / kind
            if folder.exists():
                greatest = max(
                    [greatest] + [int(p.stem) for p in folder.iterdir() if p.stem.isdigit()]
                )
        final_id = greatest + 1
        with self.db:
            self.db.execute("UPDATE samples SET final_id=? WHERE source_id=?", (final_id, sid))
        return final_id

    def stage_path(self, sid):
        if not sid.isdigit():
            raise ValueError("Non-numeric source ID")
        stage = self.work / "staging" / sid
        if stage.is_symlink() or stage.resolve() != stage:
            raise ValueError("Unsafe staging path")
        return stage

    def prepare(self, sid):
        metadata, source_checksums = self.source_manifest(sid)
        stage = self.stage_path(sid)
        if stage.exists():
            shutil.rmtree(stage)
        stage.mkdir(parents=True)
        run, cropped = (stage / "crop_work", stage / "cropped")
        (run / "receipts").mkdir(parents=True)
        for k in ("grain", "white", "mask", "metadata"):
            (cropped / k).mkdir(parents=True)
        configure_crop(str(self.source), str(run))
        plan = plan_crop(sid)
        if plan["status"] == "excluded":
            self.update(
                sid,
                "excluded",
                {"audit": plan, "source_metadata": metadata, "source_checksums": source_checksums},
            )
            shutil.rmtree(stage)
            return
        crop_sample((plan, str(cropped)))
        receipt = json.loads((run / "receipts" / (sid + ".json")).read_text())
        final_id = self.allocate(sid)
        name = f"{final_id:04d}"
        for rel in [
            f"grain/{name}.mp4",
            f"white/{name}.mp4",
            f"mask/{name}",
            f"blender/{name}.blend",
        ]:
            if (self.output / rel).exists():
                raise FileExistsError("Refuse to overwrite existing sample: " + rel)
        publish = stage / "publish"
        for kind in ("grain", "white", "mask", "blender"):
            (publish / kind).mkdir(parents=True)
        for kind in ("grain", "white"):
            (cropped / kind / (sid + ".mp4")).rename(publish / kind / (name + ".mp4"))
        (cropped / "mask" / sid).rename(publish / "mask" / name)
        mask_meta_path = publish / "mask" / name / "metadata.json"
        mask_meta = json.loads(mask_meta_path.read_text())
        mask_meta.update(
            name=name,
            dataset_split="train",
            output_id=name,
            original_id=sid,
            source_id=sid,
            source_blender_original_id=sid,
            source_blender_file=str(self.output / "blender" / (name + ".blend")),
            source_blender_directory=str(self.output / "blender"),
            source_metadata_record=f"{self.work}/append.sqlite3#samples/{sid}",
            numbering_scheme="append_after_existing_max",
            pipeline_status="verified",
        )
        mask_meta.pop("source_metadata_path", None)
        video_only = os.environ.get("WORLDGPT_VIDEO_ONLY") == "1"
        if video_only:
            # Crop validation has already inspected every hand mask. Keep the
            # metadata commit but do not accumulate per-frame images or geometry.
            for child in mask_meta_path.parent.iterdir():
                if child.is_dir():
                    shutil.rmtree(child)
            mask_meta["geometry_retained"] = False
            mask_meta["mask_frames_retained"] = False
            mask_meta.pop("source_blender_file", None)
            mask_meta.pop("source_blender_directory", None)
        else:
            os.link(self.source / "blender" / (sid + ".blend"), publish / "blender" / (name + ".blend"))
        mask_meta_path.write_text(json.dumps(mask_meta, ensure_ascii=False, indent=2))
        expected = {
            p.relative_to(publish).as_posix(): sha256(p) for p in publish.rglob("*") if p.is_file()
        }
        payload = dict(
            source_id=sid,
            final_id=final_id,
            source_metadata=metadata,
            source_checksums=source_checksums,
            final_checksums=expected,
            receipt=receipt,
        )
        self.update(sid, "ready", payload)

    def publish(self, sid):
        row = self.row(sid)
        payload = json.loads(row["payload"])
        name = f"{row['final_id']:04d}"
        stage = self.stage_path(sid) / "publish"
        commit_marker = f"mask/{name}/metadata.json"
        self.update(sid, "publishing")
        for rel in sorted(payload["final_checksums"], key=lambda x: (x == commit_marker, x)):
            digest = payload["final_checksums"][rel]
            source, dest = (self.checked_path(stage, rel), self.checked_path(self.output, rel))
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                if sha256(dest) != digest:
                    raise FileExistsError("Different content at final path: " + rel)
            else:
                if sha256(source) != digest:
                    raise ValueError("Staged content changed: " + rel)
                try:
                    os.link(source, dest)
                except OSError as error:
                    if error.errno != errno.EXDEV:
                        raise
                    # The configured final data directory can be on another disk.
                    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
                        pending = Path(f.name)
                        with source.open("rb") as original:
                            shutil.copyfileobj(original, f, 4 * 1024 * 1024)
                        f.flush()
                        os.fsync(f.fileno())
                    try:
                        if sha256(pending) != digest:
                            raise ValueError("Cross-filesystem copy changed: " + rel)
                        os.link(pending, dest)
                    finally:
                        pending.unlink(missing_ok=True)
        self.verify_final(payload)
        directories = {self.output}
        for rel in payload["final_checksums"]:
            p = self.output / rel
            with p.open("rb") as stream:
                os.fsync(stream.fileno())
            directories.update(
                (
                    parent
                    for parent in p.parents
                    if parent == self.output or self.output in parent.parents
                )
            )
        for directory in directories:
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        self.update(sid, "committed")

    def verify_final(self, payload):
        for rel, digest in payload["final_checksums"].items():
            if sha256(self.checked_path(self.output, rel)) != digest:
                raise ValueError("Final verification failed: " + rel)

    def cleanup(self, sid):
        payload = json.loads(self.row(sid)["payload"])
        self.verify_final(payload)
        self.remove_originals(sid, payload)
        self.update(sid, "cleaned")

    def cleanup_excluded(self, sid):
        row = self.row(sid)
        payload = json.loads(row["payload"])
        allowed = {
            "single_frame_hand_envelope_exceeds_576x320",
            "chroma_alignment_cannot_preserve_all_hand_pixels",
        }
        if (
            row["state"] != "excluded"
            or row["final_id"] is not None
            or payload["audit"]["reason"] not in allowed
        ):
            raise ValueError("Not an unnumbered crop exclusion")
        if "source_checksums" not in payload:
            metadata, checksums = self.source_manifest(sid)
            payload.update(source_metadata=metadata, source_checksums=checksums)
            self.update(sid, "excluded", payload)
        self.remove_originals(sid, payload)
        self.update(sid, "excluded_deleted")

    def remove_originals(self, sid, payload):
        remaining = []
        for rel, digest in payload["source_checksums"].items():
            p = self.checked_path(self.source, rel)
            if p.exists():
                if sha256(p) != digest:
                    raise ValueError("Original changed; preserving it: " + rel)
                remaining.append(p)
        marker = self.source / "metadata" / (sid + ".json")
        for p in sorted(remaining, key=lambda p: p == marker):
            p.unlink()
        mask = self.source / "mask" / sid
        if mask.exists():
            for folder, dirs, files in os.walk(mask, topdown=False):
                if not dirs and (not files):
                    Path(folder).rmdir()
                elif not any(Path(folder).iterdir()):
                    Path(folder).rmdir()
        stage = self.stage_path(sid)
        if stage.exists():
            shutil.rmtree(stage)

    def process(self, sid):
        if not self.row(sid):
            with self.db:
                self.db.execute(
                    "INSERT INTO samples(source_id,state,updated) VALUES (?, ?, ?)",
                    (sid, "preparing", time.time()),
                )
        try:
            if self.row(sid)["state"] == "preparing":
                self.prepare(sid)
            if self.row(sid)["state"] in ("ready", "publishing"):
                self.publish(sid)
            if self.row(sid)["state"] == "committed":
                self.cleanup(sid)
            if self.row(sid)["state"] == "excluded":
                self.cleanup_excluded(sid)
        except Exception as exc:
            with self.db:
                self.db.execute(
                    "UPDATE samples SET error=?,updated=? WHERE source_id=?",
                    (repr(exc), time.time(), sid),
                )
            raise
        row = self.row(sid)
        return dict(source_id=sid, final_id=row["final_id"], state=row["state"])

    def summary(self):
        return dict(
            states={
                r[0]: r[1]
                for r in self.db.execute("SELECT state,count(*) FROM samples GROUP BY state")
            },
            last_final_id=self.db.execute("SELECT MAX(final_id) FROM samples").fetchone()[0],
            errors=[
                dict(r)
                for r in self.db.execute(
                    "SELECT source_id,final_id,state,error FROM samples WHERE error IS NOT NULL"
                )
            ],
        )
