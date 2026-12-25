#!/usr/bin/env python3
"""Shared, auditable evaluation protocol. No model sampling or VAE reconstruction."""
import argparse
import hashlib
import importlib.metadata
import json
import platform
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import av
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from data_paths import DATASET, ROOT

FINGER_EVAL = DATASET / "finger/sample/eval"
PROTOCOL_VERSION = "finger-v1.1"
DEFAULT_MODEL = str(Path(__file__).resolve().parents[3] / "dataset_construction/finger/assets/models/hand_landmarker.task")

def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)

def parse_ids(spec):
    values = []
    for token in spec.split(","):
        if ":" in token:
            lo, hi = map(int, token.split(":"))
            if lo > hi:
                raise ValueError("ID ranges must be ascending")
            values.extend(range(lo, hi+1))
        else:
            values.append(int(token))
    if not values or len(values) != len(set(values)) or min(values) < 0:
        raise ValueError("IDs must be nonempty, unique, nonnegative")
    return [f"{x:04d}" for x in values]

def bbox(mask):
    y, x = np.where(mask)
    return [int(x.min()), int(y.min()), int(x.max()+1), int(y.max()+1)] if len(x) else None

def bbox_iou(a, b):
    width = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    height = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = width * height
    area_a = max(0, a[2]-a[0]) * max(0, a[3]-a[1])
    area_b = max(0, b[2]-b[0]) * max(0, b[3]-b[1])
    return inter / max(area_a + area_b - inter, 1e-12)

def reference_hands(candidates, masks, minimum_iou):
    entries = []
    for side, mask in masks.items():
        box = bbox(mask)
        if box is not None:
            entries.append({"side": side, "bbox": box, "mask_pixels": int(mask.sum()),
                            "scale": float(max(box[2]-box[0], box[3]-box[1])),
                            "points": None, "gt_detection_index": None})
    if entries and candidates:
        overlap = np.array([[bbox_iou(e["bbox"], c["bbox"]) for c in candidates] for e in entries])
        costs = np.where(overlap >= minimum_iou, 1-overlap, 1e6)
        rows, cols = linear_sum_assignment(costs)
        for r, c in zip(rows, cols):
            if overlap[r, c] >= minimum_iou:
                entries[r].update(points=candidates[c]["points"], gt_detection_index=int(c),
                                  gt_mask_bbox_iou=float(overlap[r, c]))
    return entries

def match_predictions(hands, candidates, minimum_iou=0.1):
    """Assign detections to ALL GT mask boxes, including reference-undetected hands.
    This prevents the other hand from being matched to a lone eligible reference.
    Non-overlapping detections are missing predictions, not valid NME observations.
    """
    result = {i: None for i, h in enumerate(hands) if h["points"] is not None}
    if hands and candidates:
        overlap = np.array([[bbox_iou(h["bbox"], c["bbox"]) for c in candidates] for h in hands])
        costs = np.where(overlap >= minimum_iou, 1-overlap, 1e6)
        rows, cols = linear_sum_assignment(costs)
        for r, c in zip(rows, cols):
            if r in result and overlap[r, c] >= minimum_iou:
                result[int(r)] = int(c)
    return result

def load_frames(path, indices, expected_frames, expected_fps, pattern):
    path = Path(path)
    selected = {}
    if path.is_dir():
        files = [path / pattern.format(frame=i, frame1=i+1) for i in range(expected_frames)]
        if len(set(files)) != expected_frames:
            raise ValueError("PNG pattern must uniquely encode the frame number")
        missing = [str(p) for p in files if not p.is_file()]
        if missing:
            raise FileNotFoundError(f"Incomplete frame directory: {missing[:3]}")
        extra = set(path.glob("*.png")) - set(files)
        if extra:
            raise ValueError(f"Unexpected PNG frames in {path}: {sorted(map(str, extra))[:3]}")
        for i in indices:
            with Image.open(files[i]) as im:
                selected[i] = np.asarray(im.convert("RGB")).copy()
        source = {"path": str(path.resolve()), "format": "frame_directory",
                  "frame_count": expected_frames, "fps": expected_fps,
                  "fps_source": "CLI assumption; image files do not carry time",
                  "selected_file_sha256": {str(i): sha256(files[i]) for i in indices}}
    else:
        with av.open(str(path)) as container:
            stream = container.streams.video[0]
            fps = float(stream.average_rate) if stream.average_rate else None
            if fps is None or abs(fps - expected_fps) > 1e-3:
                raise ValueError(f"{path}: fps {fps} != expected {expected_fps}")
            timestamps = []
            count = 0
            for count, frame in enumerate(container.decode(video=0), start=1):
                if frame.time is None:
                    raise ValueError(f"{path}: missing frame timestamp")
                timestamps.append(float(frame.time))
                if count-1 in indices:
                    selected[count-1] = frame.to_ndarray(format="rgb24")
            if count != expected_frames:
                raise ValueError(f"{path}: decoded {count} frames, expected {expected_frames}")
            if len(timestamps) > 1 and not np.allclose(
                    np.diff(timestamps), 1/expected_fps, rtol=0, atol=1e-3):
                raise ValueError(f"{path}: variable frame timing is unsupported")
        source = {"path": str(path.resolve()), "format": "video", "frame_count": count,
                  "fps": fps, "sha256": sha256(path),
                  "selected_timestamps_seconds": {str(i): timestamps[i] for i in indices}}
    if set(selected) != set(indices):
        raise ValueError(f"{path}: missing requested frames")
    shape = next(iter(selected.values())).shape
    if any(im.shape != shape for im in selected.values()):
        raise ValueError(f"{path}: frame dimensions change")
    source["shape_hwc"] = list(shape)
    return selected, source

def load_masks(root, clip_id, frame, shape):
    result = {}
    hashes = {}
    for side in ("left", "right"):
        path = Path(root) / clip_id / side / f"{frame+1:04d}.png"
        with Image.open(path) as im:
            mask = np.asarray(im.convert("L")) > 127
        if mask.shape != shape[:2]:
            raise ValueError(f"Mask shape mismatch: {path}")
        result[side] = mask
        hashes[side] = sha256(path)
    return result, hashes

class Detector:
    def __init__(self, model, confidence, cache):
        import mediapipe as mp
        self.mp = mp
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.settings = {"backend": "mediapipe HandLandmarker", "version": mp.__version__,
                         "mode": "IMAGE", "input": "full RGB frame, no resizing",
                         "num_hands": 2, "confidence": confidence, "model_sha256": sha256(model)}
        self.signature = json.dumps(self.settings, sort_keys=True).encode()
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),
            running_mode=mp.tasks.vision.RunningMode.IMAGE, num_hands=2,
            min_hand_detection_confidence=confidence,
            min_hand_presence_confidence=confidence, min_tracking_confidence=confidence)
        self.detector = mp.tasks.vision.HandLandmarker.create_from_options(options)

    def detect(self, rgb):
        rgb = np.ascontiguousarray(rgb)
        h = hashlib.sha256(self.signature + str(rgb.shape).encode() + rgb.tobytes()).hexdigest()
        path = self.cache / (h + ".json")
        if path.exists():
            return json.loads(path.read_text())["candidates"]
        detected = self.detector.detect(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb))
        candidates = []
        height, width = rgb.shape[:2]
        for i, landmarks in enumerate(detected.hand_landmarks):
            points = np.array([[v.x*width, v.y*height] for v in landmarks], dtype=float)
            if points.shape != (21, 2) or not np.isfinite(points).all():
                raise ValueError("Detector returned invalid landmarks")
            categories = detected.handedness[i]
            candidates.append({"points": points.tolist(),
                               "bbox": [float(points[:, 0].min()), float(points[:, 1].min()),
                                        float(points[:, 0].max()), float(points[:, 1].max())],
                               "handedness": categories[0].category_name if categories else None,
                               "handedness_score": float(categories[0].score) if categories else None})
        write_json(path, {"settings": self.settings, "candidates": candidates})
        return candidates

    def close(self):
        self.detector.close()

def mean_or_none(values):
    values = [v for v in values if v is not None]
    return float(np.mean(values)) if values else None

def summarize_clip(records, names, metrics):
    summary = {}
    all_hands = [h for r in records for h in r["hands"]]
    eligible = [h for h in all_hands if h["points"] is not None]
    common = [h for h in eligible if all(h["predictions"][n]["points"] is not None for n in names)]
    for name in names:
        matched = [h for h in eligible if h["predictions"][name]["points"] is not None]
        s = {"mask_hands": len(all_hands), "gt_detected_hands": len(eligible),
             "pred_matched_hands": len(matched), "common_matched_hands": len(common),
             "gt_detection_percent": 100*len(eligible)/len(all_hands) if all_hands else None,
             "pred_match_percent": 100*len(matched)/len(eligible) if eligible else None}
        if "pck" in metrics:
            correct = sum(h["predictions"][name]["pck"]["correct"] for h in eligible)
            s.update(pck_percent=100*correct/(21*len(eligible)) if eligible else None,
                     pck_correct=correct, pck_total=21*len(eligible))
        if "fingertip_nme" in metrics:
            # Main NME uses exactly the same hand/frame subset across all named methods.
            s["fingertip_nme_percent"] = mean_or_none(
                [h["predictions"][name]["fingertip_nme"]["nme_percent"] for h in common])
            s["fingertip_nme_percent_matched"] = mean_or_none(
                [h["predictions"][name]["fingertip_nme"]["nme_percent"] for h in matched])
        if "ssim" in metrics:
            values = [r["ssim"][name]["ssim"] for r in records]
            s["hand_ssim"] = mean_or_none(values)
            s["ssim_valid_frames"] = sum(v is not None for v in values)
        summary[name] = s
    return summary

def summarize_all(clips, names, metrics):
    result = {}
    keys = ([ "pck_percent"] if "pck" in metrics else []) + (
        ["fingertip_nme_percent", "fingertip_nme_percent_matched"] if "fingertip_nme" in metrics else []) + (
        ["hand_ssim"] if "ssim" in metrics else [])
    for name in names:
        rows = [c["summary"][name] for c in clips]
        row = {"clips": len(rows)}
        for key in keys:
            row[key] = mean_or_none([r[key] for r in rows])
            row[key + "_valid_clips"] = sum(r[key] is not None for r in rows)
        for key in ("mask_hands", "gt_detected_hands", "pred_matched_hands", "common_matched_hands"):
            row[key] = sum(r[key] for r in rows)
        row["gt_detection_percent"] = 100*row["gt_detected_hands"]/row["mask_hands"] if row["mask_hands"] else None
        row["pred_match_percent"] = 100*row["pred_matched_hands"]/row["gt_detected_hands"] if row["gt_detected_hands"] else None
        row["common_match_percent"] = 100*row["common_matched_hands"]/row["gt_detected_hands"] if row["gt_detected_hands"] else None
        if "ssim" in metrics:
            row["ssim_valid_frames"] = sum(r["ssim_valid_frames"] for r in rows)
        result[name] = row
    return result

def main(metrics):
    parser = argparse.ArgumentParser(description="Finger precision: " + ", ".join(metrics))
    parser.add_argument("--prediction", action="append", required=True, metavar="NAME=PATH_TEMPLATE",
                        help="Repeat for methods; path supports {id}; video or complete PNG frame folder")
    parser.add_argument("--gt", default=str(FINGER_EVAL / "grain/{id}.mp4"))
    parser.add_argument("--mask-root", default=str(FINGER_EVAL / "mask"))
    parser.add_argument("--ids", default="0918:1000", help="Inclusive range and/or comma-separated IDs")
    parser.add_argument("--frames", default="10,20,30,40,50,60,70,80", help="Zero-based indices")
    parser.add_argument("--expected-frames", type=int, default=81)
    parser.add_argument("--fps", type=float, default=16)
    parser.add_argument("--png-pattern", default="{frame:06d}.png", help="{frame}=0-based; {frame1}=1-based")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--confidence", type=float, default=0.5)
    parser.add_argument("--mask-match-iou", type=float, default=0.1)
    parser.add_argument("--pck-threshold", type=float, default=0.05)
    parser.add_argument("--cache-dir", default=str(ROOT / "eval/finger_cache"))
    parser.add_argument("--output", help="New or empty report directory; never overwrite prior reports")
    parser.add_argument("--check-only", action="store_true", help="Decode/check all inputs without metrics")
    args = parser.parse_args()
    try:
        ids = parse_ids(args.ids)
        frames = [int(f) for f in args.frames.split(",")]
        if not frames or frames != sorted(set(frames)) or min(frames) < 0 or max(frames) >= args.expected_frames:
            raise ValueError("Frame indices must be sorted, unique, and inside the clip")
        if args.expected_frames < 1 or args.fps <= 0:
            raise ValueError("Positive expected frame count/fps required")
        if not 0 < args.confidence <= 1 or not 0 < args.mask_match_iou <= 1 or not 0 < args.pck_threshold <= 1:
            raise ValueError("Confidence, IoU and PCK thresholds must be in (0,1]")
        predictions = {}
        for item in args.prediction:
            name, template = item.split("=", 1)
            if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or name == "gt" or name in predictions or not template:
                raise ValueError("Prediction names must be unique ASCII names (gt is reserved)")
            predictions[name] = template
        for template in [args.gt, *predictions.values()]:
            if len(ids) > 1 and "{id}" not in template:
                raise ValueError("Multiple IDs require {id} in every source path template")
        if not args.check_only and not args.output:
            raise ValueError("--output is required unless --check-only")
    except (ValueError, KeyError) as e:
        parser.error(str(e))
    out = Path(args.output) if args.output else None
    if not args.check_only:
        if out.exists() and (not out.is_dir() or any(out.iterdir())):
            parser.error("--output must be a new or empty directory")
        out.mkdir(parents=True, exist_ok=True)
    pose = "pck" in metrics or "fingertip_nme" in metrics
    detector = None
    clips = []
    versions = {}
    for package in ("numpy", "scipy", "Pillow", "av", "mediapipe"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    protocol = {
        "version": PROTOCOL_VERSION, "metrics": list(metrics), "args": vars(args),
        "ids": ids, "frame_indices_zero_based": frames,
        "created_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
        "packages": versions, "command": sys.argv,
        "script_sha256": {p.name: sha256(p) for p in sorted(Path(__file__).parent.glob("finger_*.py"))},
        "reference": "RGB GT; 2D landmarks and segmentation masks are automatic pseudo labels, not human GT",
        "normalization": "longest side of GT left/right mask bounding box in original pixels",
        "matching": "Both GT and prediction detections are independently assigned to ALL GT left/right mask boxes by one-to-one maximum bbox IoU with the same fixed minimum; only GT-detected hands are scored; no pose alignment",
        "pck": "all 21 inferred joints; Euclidean distance <= threshold*scale; missing predictions are 21 failures",
        "fingertip_nme": "100*mean(distance/scale) at joints 4,8,12,16,20; main score on common matched hand/frame subset across all methods in this invocation",
        "nme_missing": "not assigned an invented distance; excluded with match coverage reported; per-method matched NME is diagnostic only",
        "ssim": "RGB channel mean, Gaussian sigma=1.5 truncate=3.5 (11x11), K1=.01 K2=.03, data_range=255, population covariance; average map at GT union-mask centers excluding 5px image border; windows may include surrounding pixels",
        "aggregation": "PCK pooled over eligible joints per clip; NME averaged over hands per clip; SSIM averaged over selected frames per clip; final arithmetic mean over valid clips, with counts",
        "alignment": "same frame index, resolution and FPS; no resizing, registration, or dynamic time alignment",
        "limitations": "Automatic pose agreement is not anatomical correctness or 3D MPJPE. Occluded joints are detector estimates. NME subset changes if methods change. Defaults are a custom holdout; script does not independently verify training leakage.",
    }
    try:
        if pose and not args.check_only:
            detector = Detector(args.model, args.confidence, args.cache_dir)
            protocol["detector"] = detector.settings
        if not args.check_only:
            write_json(out / "protocol.json", protocol)
        for clip_id in ids:
            gt, gt_source = load_frames(args.gt.format(id=clip_id), frames, args.expected_frames, args.fps, args.png_pattern)
            videos, sources = {}, {"gt": gt_source}
            for name, template in predictions.items():
                videos[name], sources[name] = load_frames(template.format(id=clip_id), frames, args.expected_frames, args.fps, args.png_pattern)
                if sources[name]["shape_hwc"] != gt_source["shape_hwc"]:
                    raise ValueError(f"{clip_id}/{name}: resolution differs from GT")
            records = []
            for index in frames:
                masks, mask_hashes = load_masks(args.mask_root, clip_id, index, gt[index].shape)
                if args.check_only:
                    continue
                record = {"frame_index": index, "time_seconds": index/args.fps,
                          "mask_sha256": mask_hashes, "hands": [], "ssim": {}}
                if pose:
                    gt_candidates = detector.detect(gt[index])
                    hands = reference_hands(gt_candidates, masks, args.mask_match_iou)
                    record["gt_candidates"] = gt_candidates
                    record["prediction_candidates"] = {}
                    for h in hands:
                        h["predictions"] = {}
                    for name, video in videos.items():
                        candidates = detector.detect(video[index])
                        record["prediction_candidates"][name] = candidates
                        matched = match_predictions(hands, candidates, args.mask_match_iou)
                        for i, h in enumerate(hands):
                            if h["points"] is None:
                                continue
                            candidate_index = matched[i]
                            points = candidates[candidate_index]["points"] if candidate_index is not None else None
                            item = {"detection_index": candidate_index, "points": points}
                            if "pck" in metrics:
                                from finger_pck import score
                                item["pck"] = score(h["points"], points, h["scale"], args.pck_threshold)
                            if "fingertip_nme" in metrics:
                                from finger_fingertip_nme import score
                                item["fingertip_nme"] = score(h["points"], points, h["scale"])
                            h["predictions"][name] = item
                    record["hands"] = hands
                if "ssim" in metrics:
                    from finger_ssim import score
                    union = masks["left"] | masks["right"]
                    record["ssim"] = {name: score(gt[index], video[index], union) for name, video in videos.items()}
                records.append(record)
            if args.check_only:
                print(f"CHECKED {clip_id}: {len(frames)} selected frames, {len(predictions)} methods", flush=True)
                continue
            clip = {"id": clip_id, "sources": sources, "frames": records,
                    "summary": summarize_clip(records, predictions, metrics)}
            write_json(out / "clips" / (clip_id + ".json"), clip)
            clips.append(clip)
            print(json.dumps({"id": clip_id, "summary": clip["summary"]}, allow_nan=False), flush=True)
        if not args.check_only:
            report = {"status": "complete", "protocol": protocol,
                      "summary": summarize_all(clips, predictions, metrics),
                      "per_clip": {c["id"]: c["summary"] for c in clips}}
            write_json(out / "summary.json", report)
            lines = ["Finger evaluation (automatic 2D landmark proxy)", "",
                     "Macro average over clips. PCK/NME in percent; SSIM unitless.",
                     "NME uses the same commonly matched hands for every method.",
                     "Read protocol.json and clips/*.json for denominators and evidence.", ""]
            for name, row in report["summary"].items():
                lines.append(name + ": " + json.dumps(row, allow_nan=False))
            (out / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
            print(f"COMPLETE: {out / 'summary.json'}", flush=True)
    except Exception as exc:
        if out is not None and out.is_dir() and not args.check_only:
            write_json(out / "failure.json", {"status": "failed", "error": repr(exc),
                                            "completed_clips": [c["id"] for c in clips]})
        raise
    finally:
        if detector is not None:
            detector.close()
