#!/usr/bin/env python3
"""Depth inference, hand segmentation and acceptance filters."""

from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import traceback
from collections import deque
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from scipy.optimize import linear_sum_assignment
from torchvision.models.segmentation import deeplabv3_resnet50

from settings import (
    ROOT,
    acquire_gpu_slot,
    label_frame_count,
    load_config,
    read_image,
    review_frames,
    write_image,
    write_json,
)

# Offline authors' torchvision hand model; no production output changes.


class IgnoredCheckpointMetadata:
    """Inert replacement for a Lightning callback key; never imported/executed."""


def load_hand_model(device=None):
    path = ROOT / "assets/models/handseg_deeplab/checkpoint.ckpt"
    with torch.serialization.safe_globals(
        [
            (
                IgnoredCheckpointMetadata,
                "pytorch_lightning.callbacks.model_checkpoint.ModelCheckpoint",
            )
        ]
    ):
        checkpoint = torch.load(path, map_location="cpu", weights_only=True, mmap=True)
    state = {k.removeprefix("deeplab."): v for k, v in checkpoint["state_dict"].items()}
    del checkpoint
    with torch.device("meta"):
        model = deeplabv3_resnet50(
            weights=None, weights_backbone=None, num_classes=2, aux_loss=False
        ).eval()
    model.load_state_dict(state, strict=True, assign=True)
    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    model = model.to(device)
    print(f"All torchvision checkpoint tensors loaded strictly on {device}", flush=True)
    return model


def predict_hand(model, bgr, size=512):
    pil = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    rgb = (
        np.asarray(pil.resize((size, size), Image.Resampling.BILINEAR)).astype(
            np.float32
        )
        / 255
    )
    rgb = (rgb - np.array([0.485, 0.456, 0.406], np.float32)) / np.array(
        [0.229, 0.224, 0.225], np.float32
    )
    device = next(model.parameters()).device
    inputs = torch.from_numpy(rgb.transpose(2, 0, 1).copy())[None].to(device)
    # Keep the audit in full precision when moving its inference to the GPU.
    with torch.inference_mode(), torch.backends.cudnn.flags(allow_tf32=False):
        logits = model(inputs)["out"]
        logits = torch.nn.functional.interpolate(
            logits, bgr.shape[:2], mode="bilinear", align_corners=False
        )
        prob = logits.softmax(1)[0, 1].cpu().numpy()
    return ((prob > 0.5).astype(np.uint8), prob)


# Conservative disagreement metrics; the secondary model is not ground truth.

OVERREACH_THRESHOLDS = {
    "support_probability": 0.1,
    "dilation_size": 7,
    "minimum_mask_pixels": 500,
    "minimum_unsupported_pixels": 500,
    "minimum_unsupported_fraction": 0.15,
    "minimum_distinct_frames": 2,
}


def measure_overreach(labels, probability):
    if labels.shape != probability.shape or not np.isin(labels, [0, 1, 2]).all():
        raise ValueError("Invalid mask/probability shape or labels")
    if not np.isfinite(probability).all():
        raise ValueError("Nonfinite secondary-model probabilities")
    support = (
        cv2.dilate(
            (probability >= OVERREACH_THRESHOLDS["support_probability"]).astype(
                np.uint8
            ),
            np.ones((OVERREACH_THRESHOLDS["dilation_size"],) * 2, np.uint8),
        )
        > 0
    )
    records = []
    for side in [1, 2]:
        mask = labels == side
        area = int(mask.sum())
        count = int((mask & ~support).sum())
        fraction = count / area if area else 0.0
        records.append(
            {
                "side": side,
                "mask_pixels": area,
                "unsupported_pixels": count,
                "unsupported_fraction": fraction,
                "potential_overreach": area
                >= OVERREACH_THRESHOLDS["minimum_mask_pixels"]
                and count >= OVERREACH_THRESHOLDS["minimum_unsupported_pixels"]
                and (fraction >= OVERREACH_THRESHOLDS["minimum_unsupported_fraction"]),
            }
        )
    return (records, (labels > 0) & ~support)


# Conservative review flag; dataset projections are not pixel ground truth.


def _potential_missing_runs(observations, missing):
    joints = observations["joints"]
    projected = joints @ observations["K"].T
    with np.errstate(divide="ignore", invalid="ignore"):
        xy = projected[..., :2] / projected[..., 2:3]
    w, h = (int(observations["width"]), int(observations["height"]))
    core = xy[:, :, [0, 5, 9, 13, 17]]
    inside = (
        (core[..., 0] > 64)
        & (core[..., 0] < w - 64)
        & (core[..., 1] > 64)
        & (core[..., 1] < h - 64)
    ).all(-1)
    confidence = np.median(np.nan_to_num(observations["confidence"], nan=0), axis=-1)
    spans = np.ptp(xy, axis=2)
    expected = (
        inside
        & (confidence >= 0.5)
        & (np.prod(spans, axis=-1) > 1000)
        & (joints[..., 2] > 0).all(-1)
        & np.isfinite(xy).all(axis=(2, 3))
    )
    suspect = expected & missing
    runs = []
    for side in range(2):
        start = None
        for frame in range(len(suspect) + 1):
            active = frame < len(suspect) and bool(suspect[frame, side])
            if active and start is None:
                start = frame
            if not active and start is not None:
                if frame - start >= 4:
                    runs.append(
                        {
                            "side": side + 1,
                            "first_frame": start + 1,
                            "last_frame": frame,
                            "frames": frame - start,
                        }
                    )
                start = None
    return runs


def potential_missing_hand_runs(observations, areas):
    return _potential_missing_runs(observations, np.asarray(areas) < 100)


def potential_missing_landmark_runs(observations, landmarks):
    """Preflight only: missing RGB landmarks for an annotated in-frame hand.

    This neither generates masks nor substitutes projected joints for RGB
    geometry. Full mask checks still run for clips that pass this preflight.
    """
    return _potential_missing_runs(
        observations, ~np.isfinite(landmarks).all(axis=(2, 3))
    )


# Retain conservative RGB-supported islands already present in SAM output.

COMPONENT_THRESHOLDS = {
    "minimum_pixels": 100,
    "maximum_chroma_distance": 18,
    "minimum_color_fraction": 0.8,
    "minimum_forward_palm_units": 0.4,
    "maximum_fraction_of_main_hand": 0.35,
}


def retain_supported_components(rgb, old, removed, points):
    chroma = cv2.cvtColor(rgb, cv2.COLOR_BGR2LAB)[..., 1:].astype(np.float32)
    kept = np.zeros_like(old)
    records = []
    if np.any((old > 0) & (removed > 0)):
        raise ValueError("Island overlaps existing label")
    for side in [1, 2]:
        p = points[side - 1]
        if not np.isfinite(p).all():
            continue
        core = cv2.erode((old == side).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
        if core.sum() < 100:
            continue
        median = np.median(chroma[core], axis=0)
        wrist = p[0]
        axis = p[[5, 9, 13, 17]].mean(0) - wrist
        den = float(axis @ axis)
        if den < 1:
            continue
        main_pixels = int((old == side).sum())
        n, labels, stats, centers = cv2.connectedComponentsWithStats(
            (removed == side).astype(np.uint8), 8
        )
        for c in range(1, n):
            area = int(stats[c, 4])
            if area < 25:
                continue
            mask = labels == c
            color = float(
                (
                    np.linalg.norm(chroma[mask] - median, axis=1)
                    <= COMPONENT_THRESHOLDS["maximum_chroma_distance"]
                ).mean()
            )
            forward = float((centers[c] - wrist) @ axis / den)
            keep = (
                area >= COMPONENT_THRESHOLDS["minimum_pixels"]
                and color >= COMPONENT_THRESHOLDS["minimum_color_fraction"]
                and (forward >= COMPONENT_THRESHOLDS["minimum_forward_palm_units"])
                and (
                    area
                    <= main_pixels
                    * COMPONENT_THRESHOLDS["maximum_fraction_of_main_hand"]
                )
            )
            if keep:
                kept[mask] = side
            records.append(
                {
                    "side": side,
                    "pixels": area,
                    "bbox_xywh": stats[c, :4].tolist(),
                    "color_fraction": color,
                    "forward_palm_units": forward,
                    "main_hand_pixels": main_pixels,
                    "keep": keep,
                }
            )
    return (np.where(kept > 0, kept, old).astype(np.uint8), kept, records)


# Flag an empty side mask despite in-frame RGB hand landmarks; no correction.

PRESENCE_THRESHOLDS = {"minimum_in_frame_landmarks": 17, "maximum_mask_pixels": 0}


def audit_observed_presence(areas, landmarks):
    areas, landmarks = (np.asarray(areas), np.asarray(landmarks))
    if (
        areas.ndim != 2
        or areas.shape[1:] != (2,)
        or len(areas) < 5
        or (landmarks.shape != (len(areas), 2, 21, 2))
    ):
        raise ValueError("Expected matching frames of two hand areas and RGB landmarks")
    if not np.isfinite(areas).all() or (areas < 0).any():
        raise ValueError("Invalid mask areas")
    finite = np.isfinite(landmarks).all(axis=(2, 3))
    inside = (
        (landmarks[..., 0] >= 0)
        & (landmarks[..., 0] < 960)
        & (landmarks[..., 1] >= 0)
        & (landmarks[..., 1] < 540)
    ).sum(axis=2)
    checked = finite & (inside >= PRESENCE_THRESHOLDS["minimum_in_frame_landmarks"])
    alerts = [
        {
            "frame": int(frame + 1),
            "side": int(side + 1),
            "mask_pixels": int(areas[frame, side]),
            "in_frame_landmarks": int(inside[frame, side]),
        }
        for frame, side in np.argwhere(checked & (areas == 0))
    ]
    return {
        "status": "needs_review" if alerts else "no_observed_hand_empty_mask_alert",
        "requires_review": bool(alerts),
        "thresholds": PRESENCE_THRESHOLDS,
        "checked_hand_frames": int(checked.sum()),
        "alerts": alerts,
        "scope": "Finite RGB landmarks with at least17 of21 points inside960x540, but zero same-side mask pixels. Review signal only: tracked points can persist through occlusion. No labels changed.",
    }


# Recover short RGB detector gaps with independently detected image crops.


def recover_landmarks(landmarks, projected, read_frame, width=960, height=540):
    import mediapipe as mp

    result = landmarks.copy()
    observed = np.isfinite(landmarks[:, :, 0, 0])
    records = []
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(
            model_asset_buffer=(
                ROOT / "assets/models/hand_landmarker.task"
            ).read_bytes()
        ),
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
    )
    with mp.tasks.vision.HandLandmarker.create_from_options(options) as detector:
        for side in range(2):
            valid = np.flatnonzero(observed[:, side])
            if not len(valid):
                continue
            for frame in np.flatnonzero(~observed[:, side]):
                nearest = int(valid[np.argmin(np.abs(valid - frame))])
                if abs(nearest - frame) > 16:
                    continue
                anchor = landmarks[nearest, side]
                delta = projected[frame, side, 0] - projected[nearest, side, 0]
                if not np.isfinite(delta).all() or np.linalg.norm(delta) > 120:
                    delta = np.zeros(2)
                predicted = anchor + delta
                span = float(np.ptp(anchor, axis=0).max())
                pad = span * 0.7 + 24
                low = np.maximum(np.floor(predicted.min(0) - pad), 0).astype(int)
                high = np.minimum(
                    np.ceil(predicted.max(0) + pad), [width, height]
                ).astype(int)
                if np.min(high - low) < 32:
                    continue
                rgb = read_frame(int(frame))
                crop = cv2.resize(rgb[low[1] : high[1], low[0] : high[0]], (512, 512))
                detection = detector.detect(
                    mp.Image(
                        image_format=mp.ImageFormat.SRGB,
                        data=cv2.cvtColor(crop, cv2.COLOR_BGR2RGB),
                    )
                )
                candidates = [
                    np.array(
                        [
                            [
                                p.x * (high[0] - low[0]) + low[0],
                                p.y * (high[1] - low[1]) + low[1],
                            ]
                            for p in hand
                        ],
                        np.float32,
                    )
                    for hand in detection.hand_landmarks
                ]
                candidates.sort(
                    key=lambda p: float(np.linalg.norm(p[0] - predicted[0]))
                )
                for points in candidates:
                    distance = float(np.linalg.norm(points[0] - predicted[0]))
                    if distance > max(60, span * 0.75):
                        continue
                    other = result[frame, 1 - side]
                    if (
                        np.isfinite(other).all()
                        and np.linalg.norm(points[0] - other[0]) < 40
                    ):
                        continue
                    result[frame, side] = points
                    records.append(
                        {
                            "frame": int(frame + 1),
                            "side": side + 1,
                            "anchor_frame": nearest + 1,
                            "roi": np.r_[low, high].tolist(),
                            "wrist_distance_to_prediction": distance,
                        }
                    )
                    break
    return (result, records)


# Flag isolated hand-mask relocation or collapse; no mask correction.

TEMPORAL_THRESHOLDS = {
    "minimum_side_pixels": 500,
    "maximum_current_neighbor_iou": 0.1,
    "minimum_neighbor_neighbor_iou": 0.6,
    "collapse_minimum_neighbor_pixels": 2000,
    "collapse_maximum_current_fraction": 0.3,
    "collapse_minimum_neighbor_area_ratio": 0.75,
    "collapse_minimum_neighbor_iou": 0.2,
}


def mask_iou(a, b):
    return float(np.count_nonzero(a & b) / max(1, np.count_nonzero(a | b)))


def measure_temporal_masks(previous, current, following, frame):
    records = []
    for side in (1, 2):
        a, b, c = [labels == side for labels in (previous, current, following)]
        areas = [int(mask.sum()) for mask in (a, b, c)]
        ab, bc, ac = (mask_iou(a, b), mask_iou(b, c), mask_iou(a, c))
        suspicious = (
            min(areas) >= TEMPORAL_THRESHOLDS["minimum_side_pixels"]
            and max(ab, bc) <= TEMPORAL_THRESHOLDS["maximum_current_neighbor_iou"]
            and (ac >= TEMPORAL_THRESHOLDS["minimum_neighbor_neighbor_iou"])
        )
        collapse = (
            min(areas[0], areas[2])
            >= TEMPORAL_THRESHOLDS["collapse_minimum_neighbor_pixels"]
            and areas[1]
            <= min(areas[0], areas[2])
            * TEMPORAL_THRESHOLDS["collapse_maximum_current_fraction"]
            and (
                min(areas[0], areas[2]) / max(1, areas[0], areas[2])
                >= TEMPORAL_THRESHOLDS["collapse_minimum_neighbor_area_ratio"]
            )
            and (ac >= TEMPORAL_THRESHOLDS["collapse_minimum_neighbor_iou"])
        )
        records.append(
            {
                "frame": frame,
                "side": side,
                "areas": areas,
                "previous_current_iou": ab,
                "current_next_iou": bc,
                "previous_next_iou": ac,
                "potential_isolated_jump": suspicious,
                "potential_isolated_collapse": collapse,
            }
        )
    return records


def audit_temporal_masks(
    labels_dir, output_dir=None, reference_dir=None, overrides=None
):
    labels_dir = Path(labels_dir)
    frame_count = label_frame_count(labels_dir)
    frames = deque(maxlen=3)
    records = []
    for number in range(1, frame_count + 1):
        path = (overrides or {}).get(number, labels_dir / f"{number:04d}.png")
        labels = read_image(path, 0)
        if labels.shape != (540, 960) or not np.isin(labels, [0, 1, 2]).all():
            raise ValueError(f"Invalid temporal-audit labels at {number}")
        frames.append(labels)
        if len(frames) == 3:
            records.extend(measure_temporal_masks(*frames, frame=number - 1))
    alerts = [
        r
        for r in records
        if r["potential_isolated_jump"] or r["potential_isolated_collapse"]
    ]
    report = {
        "status": "needs_review"
        if alerts
        else "no_isolated_mask_jump_or_collapse_alert",
        "requires_review": bool(alerts),
        "thresholds": TEMPORAL_THRESHOLDS,
        "frames_checked": list(range(2, frame_count)),
        "alerts": alerts,
        "records": records,
        "scope": "Flags isolated relocation or a severe single-frame area collapse between similarly sized overlapping neighboring masks. Review alarms only: real occlusion or rapid motion may trigger them. No masks modified and no exact-alignment certification.",
    }
    if output_dir is not None:
        write_json(Path(output_dir) / "report.json", report)
    return report


# Flag an empty endpoint hand mask after two overlapping interior masks.

BOUNDARY_THRESHOLDS = {
    "maximum_endpoint_pixels": 0,
    "minimum_neighbor_pixels": 2000,
    "minimum_neighbor_iou": 0.2,
    "minimum_neighbor_area_ratio": 0.5,
    "minimum_neighbor_border_margin": 10,
}


def measure_boundary_masks(read_frame, frame_count=160):
    records = []
    for endpoint, neighbors in [
        (1, [2, 3]),
        (frame_count, [frame_count - 1, frame_count - 2]),
    ]:
        arrays = [read_frame(f) for f in [endpoint] + neighbors]
        if any(
            (x.shape != (540, 960) or not np.isin(x, [0, 1, 2]).all() for x in arrays)
        ):
            raise ValueError("Invalid boundary audit labels")
        for side in [1, 2]:
            masks = [x == side for x in arrays]
            areas = [int(x.sum()) for x in masks]
            overlap = float(
                np.count_nonzero(masks[1] & masks[2])
                / max(1, np.count_nonzero(masks[1] | masks[2]))
            )
            ratio = min(areas[1:]) / max(1, max(areas[1:]))
            margins = []
            for mask in masks[1:]:
                yy, xx = np.where(mask)
                margins.append(
                    int(min(xx.min(), yy.min(), 959 - xx.max(), 539 - yy.max()))
                    if len(xx)
                    else -1
                )
            flagged = (
                areas[0] <= BOUNDARY_THRESHOLDS["maximum_endpoint_pixels"]
                and min(areas[1:]) >= BOUNDARY_THRESHOLDS["minimum_neighbor_pixels"]
                and (overlap >= BOUNDARY_THRESHOLDS["minimum_neighbor_iou"])
                and (ratio >= BOUNDARY_THRESHOLDS["minimum_neighbor_area_ratio"])
                and (
                    min(margins)
                    >= BOUNDARY_THRESHOLDS["minimum_neighbor_border_margin"]
                )
            )
            records.append(
                {
                    "frame": endpoint,
                    "side": side,
                    "neighbor_frames": neighbors,
                    "areas_endpoint_then_neighbors": areas,
                    "neighbor_iou": overlap,
                    "neighbor_area_ratio": ratio,
                    "neighbor_border_margins": margins,
                    "potential_boundary_disappearance": bool(flagged),
                }
            )
    alerts = [r for r in records if r["potential_boundary_disappearance"]]
    return {
        "status": "needs_review" if alerts else "no_boundary_disappearance_alert",
        "requires_review": bool(alerts),
        "frames_checked": [1, frame_count],
        "thresholds": BOUNDARY_THRESHOLDS,
        "alerts": alerts,
        "records": records,
        "scope": "An empty first/last same-side mask next to two substantial overlapping masks away from frame edges triggers review. True fast occlusion or motion can also trigger this; no labels changed, no visual acceptance or exact-alignment certification.",
    }


def audit_boundary_masks(labels_dir, output_path=None):
    report = measure_boundary_masks(
        lambda f: read_image(Path(labels_dir) / f"{f:04d}.png", 0),
        label_frame_count(labels_dir),
    )
    if output_path is not None:
        write_json(output_path, report)
    return report


# Flag partial endpoint collapse next to three stable interior hand masks.

ENDPOINT_THRESHOLDS = dict(
    maximum_endpoint_ratio=0.45,
    minimum_reference_median=2000,
    minimum_neighbor_iou=0.6,
    minimum_neighbor_area_ratio=0.7,
    minimum_neighbor_border_margin=10,
)


def measure_endpoint_masks(read_frame, frame_count=160):
    records = []
    for endpoint, neighbors in [
        (1, [3, 4, 5]),
        (frame_count, [frame_count - 2, frame_count - 3, frame_count - 4]),
    ]:
        arrays = [read_frame(f) for f in [endpoint] + neighbors]
        if any(
            (a.shape != (540, 960) or not np.isin(a, [0, 1, 2]).all() for a in arrays)
        ):
            raise ValueError("Invalid endpoint labels")
        for side in [1, 2]:
            masks = [a == side for a in arrays]
            areas = [int(a.sum()) for a in masks]
            median = float(np.median(areas[1:]))
            ratio = areas[0] / max(1.0, median)
            ious = [
                float(np.count_nonzero(a & b) / max(1, np.count_nonzero(a | b)))
                for a, b in zip(masks[1:-1], masks[2:])
            ]
            margins = []
            for mask in masks[1:]:
                yy, xx = np.where(mask)
                margins.append(
                    int(min(xx.min(), yy.min(), 959 - xx.max(), 539 - yy.max()))
                    if len(xx)
                    else -1
                )
            area_ratio = min(areas[1:]) / max(1, max(areas[1:]))
            flag = (
                0 < areas[0]
                and ratio < ENDPOINT_THRESHOLDS["maximum_endpoint_ratio"]
                and (median >= ENDPOINT_THRESHOLDS["minimum_reference_median"])
                and (min(ious) >= ENDPOINT_THRESHOLDS["minimum_neighbor_iou"])
                and (area_ratio >= ENDPOINT_THRESHOLDS["minimum_neighbor_area_ratio"])
                and (
                    min(margins)
                    >= ENDPOINT_THRESHOLDS["minimum_neighbor_border_margin"]
                )
            )
            records.append(
                dict(
                    frame=endpoint,
                    side=side,
                    reference_frames=neighbors,
                    areas=areas,
                    ratio=ratio,
                    neighbor_iou=ious,
                    neighbor_area_ratio=area_ratio,
                    neighbor_border_margins=margins,
                    flag=bool(flag),
                )
            )
    return records


def audit_endpoint_masks(labels_dir, output_path=None):
    frame_count = label_frame_count(labels_dir)
    records = measure_endpoint_masks(
        lambda f: read_image(Path(labels_dir) / f"{f:04d}.png", 0), frame_count
    )
    alerts = [r for r in records if r["flag"]]
    report = dict(
        status="needs_review" if alerts else "no_partial_endpoint_collapse_alert",
        requires_review=bool(alerts),
        thresholds=ENDPOINT_THRESHOLDS,
        frames_checked=[1, frame_count],
        alerts=alerts,
        records=records,
        scope="Nonempty endpoint below45% of three stable interior masks, away from image borders. Review signal only: true occlusion can also reduce area. No labels changed or visual acceptance.",
    )
    if output_path is not None:
        write_json(output_path, report)
    return report


# Flag mask pixels far from same-frame RGB landmarks; never correct labels.

SPATIAL_THRESHOLDS = {
    "minimum_padding_pixels": 48,
    "padding_hand_diagonal_fraction": 0.5,
    "minimum_outside_pixels": 500,
    "minimum_outside_fraction": 0.15,
}


def measure_spatial_masks(labels, points, frame):
    if labels.shape != (540, 960) or not np.isin(labels, [0, 1, 2]).all():
        raise ValueError("Expected 540x960 hand labels")
    if points.shape != (2, 21, 2):
        raise ValueError("Expected two RGB landmark sets")
    records = []
    for side in (1, 2):
        p = points[side - 1]
        if not np.isfinite(p).all():
            records.append(
                {
                    "frame": frame,
                    "side": side,
                    "checked": False,
                    "reason": "missing finite RGB landmarks",
                }
            )
            continue
        low, high = (p.min(0), p.max(0))
        pad = max(
            SPATIAL_THRESHOLDS["minimum_padding_pixels"],
            float(np.linalg.norm(high - low))
            * SPATIAL_THRESHOLDS["padding_hand_diagonal_fraction"],
        )
        low, high = (low - pad, high + pad)
        yy, xx = np.nonzero(labels == side)
        outside = int(
            ((xx < low[0]) | (xx > high[0]) | (yy < low[1]) | (yy > high[1])).sum()
        )
        fraction = outside / max(1, len(xx))
        alert = (
            outside >= SPATIAL_THRESHOLDS["minimum_outside_pixels"]
            and fraction >= SPATIAL_THRESHOLDS["minimum_outside_fraction"]
        )
        records.append(
            {
                "frame": frame,
                "side": side,
                "checked": True,
                "mask_pixels": len(xx),
                "outside_pixels": outside,
                "outside_fraction": fraction,
                "expanded_bbox_xyxy": [*low.tolist(), *high.tolist()],
                "potential_spatial_overreach": alert,
            }
        )
    return records


def summarize_spatial_masks(records):
    alerts = [r for r in records if r.get("potential_spatial_overreach")]
    return {
        "status": "needs_review" if alerts else "no_far_mask_overreach_alert",
        "requires_review": bool(alerts),
        "thresholds": SPATIAL_THRESHOLDS,
        "alerts": alerts,
        "records": records,
        "scope": "Large mask regions outside generously padded same-frame RGB landmark bounds. Review alarm only; landmarks are not segmentation ground truth. No labels changed.",
    }


def audit_spatial_masks(labels_dir, landmarks, output=None):
    landmarks = np.asarray(landmarks)
    if landmarks.ndim != 4 or landmarks.shape[1:] != (2, 21, 2) or len(landmarks) < 5:
        raise ValueError("Expected matching frames of RGB landmarks")
    records = []
    for frame in range(1, len(landmarks) + 1):
        records.extend(
            measure_spatial_masks(
                read_image(Path(labels_dir) / f"{frame:04d}.png", 0),
                landmarks[frame - 1],
                frame,
            )
        )
    report = summarize_spatial_masks(records)
    if output is not None:
        write_json(output, report)
    return report


# Secondary RGB model flags omitted hands and large mask overreach; never creates masks.

SINGLE_OMISSION_THRESHOLDS = {
    "minimum_component_pixels": 3000,
    "maximum_component_pixels": 15000,
    "minimum_high_confidence_pixels": 2500,
    "minimum_high_confidence_fraction": 0.8,
    "maximum_covered_fraction": 0.2,
}


def strong_single_omissions(alerts):
    """Hold a large, mostly confident, uncovered hand beside a near-empty side.

    This is still model disagreement requiring review, never hand ground truth.
    Small object predictions and very large sleeve-like regions retain the
    repeated-frame rule. The size interval is a conservative review heuristic.
    """
    t = SINGLE_OMISSION_THRESHOLDS
    return [
        a
        for a in alerts
        if a.get("potential_omission")
        and a["pixels"] >= t["minimum_component_pixels"]
        and (a["pixels"] <= t["maximum_component_pixels"])
        and (a["high_confidence_pixels"] >= t["minimum_high_confidence_pixels"])
        and (
            a["high_confidence_pixels"] / a["pixels"]
            >= t["minimum_high_confidence_fraction"]
        )
        and (a["covered_fraction"] < t["maximum_covered_fraction"])
    ]


def needs_review(alerts):
    return len({a["frame"] for a in alerts}) >= 2


def neighboring_overreach_frames(alerts, checked_frames, frame_count=160):
    flagged = sorted({entry["frame"] for entry in alerts})
    if len(flagged) != 1:
        return []
    return [
        frame
        for frame in [flagged[0] - 2, flagged[0] + 2]
        if 1 <= frame <= frame_count and frame not in checked_frames
    ]


def audit_coverage(
    work, labels_dir=None, model=None, output_dir=None, adaptive_overreach=False
):
    source = json.loads((work / "source_report.json").read_text(encoding="utf-8"))
    labels_dir = labels_dir or work / "labels"
    torch.set_num_threads(max(1, int(os.environ.get("OMP_NUM_THREADS", "4"))))
    cv2.setNumThreads(max(1, int(os.environ.get("OMP_NUM_THREADS", "4"))))
    if model is None:
        model = load_hand_model()
    frames = review_frames(source["frames"])
    records = []
    alerts = []
    disagreements = []
    overreach_alerts = []
    additional_frames = []
    cap = cv2.VideoCapture(str(ROOT / "data/raw" / (source["episode"] + ".mp4")))
    try:
        for frame in frames:
            cap.set(cv2.CAP_PROP_POS_FRAMES, source["source_frames"][frame - 1])
            ok, rgb = cap.read()
            if not ok:
                raise ValueError("Cannot decode coverage-audit source frame")
            rgb = cv2.resize(
                rgb, (source["width"], source["height"]), interpolation=cv2.INTER_AREA
            )
            labels = read_image(labels_dir / f"{frame:04d}.png", 0)
            if labels.shape != rgb.shape[:2] or not np.isin(labels, [0, 1, 2]).all():
                raise ValueError("Invalid hand labels for coverage audit")
            side_pixels = [int((labels == side).sum()) for side in [1, 2]]
            near_empty_sides = [
                side + 1 for side, count in enumerate(side_pixels) if count < 100
            ]
            binary, prob = predict_hand(model, rgb, 512)
            overreach, _ = measure_overreach(labels, prob)
            for entry in overreach:
                if entry["potential_overreach"]:
                    overreach_alerts.append({"frame": frame, **entry})
            n, cc, stats, _ = cv2.connectedComponentsWithStats(
                binary.astype(np.uint8), 8
            )
            covered = (
                cv2.dilate((labels > 0).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
            )
            components = []
            for obj in range(1, n):
                component = cc == obj
                area = int(stats[obj, cv2.CC_STAT_AREA])
                if area < 300:
                    continue
                core = component & (prob >= 0.9)
                core_area = int(core.sum())
                fraction = float((component & covered).sum() / area)
                disagreement = core_area >= 150 and fraction < 0.2
                suspicious = disagreement and bool(near_empty_sides)
                entry = {
                    "pixels": area,
                    "high_confidence_pixels": core_area,
                    "covered_fraction": fraction,
                    "box_xywh": stats[obj, :4].tolist(),
                    "model_disagreement": disagreement,
                    "potential_omission": suspicious,
                }
                components.append(entry)
                if disagreement:
                    disagreements.append({"frame": frame, **entry})
                if suspicious:
                    alerts.append({"frame": frame, **entry})
            records.append(
                {
                    "frame": frame,
                    "components": components,
                    "side_pixels": side_pixels,
                    "near_empty_sides": near_empty_sides,
                    "overreach": overreach,
                }
            )
            if adaptive_overreach and len(records) == 5:
                additional_frames = neighboring_overreach_frames(
                    overreach_alerts, frames, source["frames"]
                )
                frames.extend(additional_frames)
    finally:
        cap.release()
    strong_omissions = strong_single_omissions(alerts)
    requires_review = (
        needs_review(alerts) or needs_review(overreach_alerts) or bool(strong_omissions)
    )
    report = {
        "episode": source["episode"],
        "source_frames": source["source_frames"],
        "checked_frames": frames,
        "status": "needs_review"
        if requires_review
        else "no_repeated_sampled_hand_mask_alert",
        "requires_review": requires_review,
        "minimum_distinct_alert_frames": 2,
        "adaptive_overreach_enabled": adaptive_overreach,
        "additional_neighbor_frames": additional_frames,
        "near_empty_side_threshold_pixels": 100,
        "strong_single_omission_alerts": strong_omissions,
        "strong_single_omission_thresholds": SINGLE_OMISSION_THRESHOLDS,
        "alerts": alerts,
        "overreach_alerts": overreach_alerts,
        "overreach_thresholds": OVERREACH_THRESHOLDS,
        "model_disagreements": disagreements,
        "records": records,
        "independent_ground_truth": False,
        "note": "Secondary RGB model flags repeated omission/overreach or one large mostly high-confidence uncovered hand when an output side is near empty. All flags require review and are not ground truth. Sparse probes and optional neighbor checks cannot certify full hand coverage or correct boundaries. No masks are generated or changed.",
    }
    destination = output_dir or work
    destination.mkdir(parents=True, exist_ok=True)
    write_json(destination / "semantic_coverage_audit.json", report)
    return report


# Per-clip RGB depth and hand segmentation for the accepted source-view method.


def build_inputs(work):
    for repo in ["depth_anything_v2_repo", "sam2_repo"]:
        sys.path.insert(0, str(ROOT / "work/vendor" / repo))
    import mediapipe as mp
    from depth_anything_v2.dpt import DepthAnythingV2
    from sam2.build_sam import build_sam2, build_sam2_video_predictor
    from sam2.sam2_image_predictor import SAM2ImagePredictor

    torch.set_num_threads(max(1, int(os.environ.get("OMP_NUM_THREADS", "4"))))
    cv2.setNumThreads(max(1, int(os.environ.get("OMP_NUM_THREADS", "4"))))
    obs = np.load(work / "observations.npz")
    frame_count = len(obs["source_frames"])
    w, h = (int(obs["width"]), int(obs["height"]))
    projected = obs["joints"] @ obs["K"].T
    projected = projected[..., :2] / projected[..., 2:3]
    for sub in ["depth", "labels", "tracking_input"]:
        (work / sub).mkdir(exist_ok=True)
    landmarks = np.full((frame_count, 2, 21, 2), np.nan, np.float32)
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(
            model_asset_buffer=(
                ROOT / "assets/models/hand_landmarker.task"
            ).read_bytes()
        ),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    with mp.tasks.vision.HandLandmarker.create_from_options(options) as detector:
        for i in range(frame_count):
            rgb = read_image(work / "reference" / f"{i + 1:04d}.png")
            found = detector.detect_for_video(
                mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=cv2.cvtColor(rgb, cv2.COLOR_BGR2RGB),
                ),
                round(i * 1000 / 16),
            )
            candidates = [
                np.array([[q.x * w, q.y * h] for q in hand])
                for hand in found.hand_landmarks
            ]
            if candidates:
                cost = np.array(
                    [
                        [np.linalg.norm(hand[0] - target[0]) for target in projected[i]]
                        for hand in candidates
                    ]
                )
                rows, cols = linear_sum_assignment(cost)
                for row, col in zip(rows, cols):
                    if cost[row, col] < 180:
                        landmarks[i, col] = candidates[row]
            write_image(work / "tracking_input" / f"{i:04d}.jpg", rgb)
    crop_records = []
    if not np.isfinite(landmarks[:, :, 0, 0]).all():
        landmarks, crop_records = recover_landmarks(
            landmarks,
            projected,
            lambda i: read_image(work / "reference" / f"{i + 1:04d}.png"),
            w,
            h,
        )
    write_json(
        work / "rgb_crop_recovery.json",
        {
            "method": "RGB crop detection at unchanged 0.5 confidence thresholds",
            "records": crop_records,
        },
    )
    detected = np.isfinite(landmarks[..., 0, 0])
    detected_fraction = float(detected.any(1).mean())
    if detected_fraction < 0.8:
        np.save(work / "rgb_landmarks_before_gap_fill.npy", landmarks)
        missing_before_fill = {
            side: (
                np.flatnonzero(~np.isfinite(landmarks[:, index]).all(axis=(1, 2))) + 1
            ).tolist()
            for index, side in enumerate(["left", "right"])
        }
        write_json(
            work / "quality_gate.json",
            {
                "status": "needs_review",
                "reason": "RGB hand detection coverage",
                "coverage": detected_fraction,
                "stage": "RGB_coverage_preflight",
                "rgb_missing_landmark_frames": missing_before_fill,
                "landmark_evidence": "rgb_landmarks_before_gap_fill.npy",
                "landmark_evidence_stage": "Direct RGB detections and crop recovery before gap filling",
                "depth_and_segmentation_run": False,
                "independent_ground_truth": False,
                "pixel_exact_reconstruction_certified": False,
            },
        )
        raise ValueError(f"QUALITY_REVIEW: RGB hand coverage {detected_fraction:.3f}")
    for side in range(2):
        valid = np.flatnonzero(detected[:, side])
        for lo, hi in zip(valid[:-1], valid[1:]):
            if 1 < hi - lo <= 8:
                for frame in range(lo + 1, hi):
                    alpha = (frame - lo) / (hi - lo)
                    landmarks[frame, side] = (
                        landmarks[lo, side] * (1 - alpha) + landmarks[hi, side] * alpha
                    )
    gray_cache = {}

    def gray(frame):
        if frame not in gray_cache:
            gray_cache[frame] = cv2.cvtColor(
                read_image(work / "reference" / f"{frame + 1:04d}.png"),
                cv2.COLOR_BGR2GRAY,
            )
        return gray_cache[frame]

    def track(previous, current, points):
        before = points.astype(np.float32).reshape(-1, 1, 2)
        after, ok, _ = cv2.calcOpticalFlowPyrLK(
            gray(previous), gray(current), before, None, winSize=(31, 31), maxLevel=4
        )
        back, ok_back, _ = cv2.calcOpticalFlowPyrLK(
            gray(current), gray(previous), after, None, winSize=(31, 31), maxLevel=4
        )
        good = (
            (ok[:, 0] > 0)
            & (ok_back[:, 0] > 0)
            & (np.linalg.norm(back[:, 0] - before[:, 0], axis=1) < 2)
        )
        if good.mean() < 0.6 or good[[0, 5, 9, 13, 17]].sum() < 4:
            return None
        return after[:, 0]

    flowed = []
    for side in range(2):
        valid = np.flatnonzero(detected[:, side])
        if not len(valid):
            continue
        if 0 < valid[0] <= 16:
            for frame in range(int(valid[0]) - 1, -1, -1):
                tracked = track(frame + 1, frame, landmarks[frame + 1, side])
                if tracked is None:
                    break
                landmarks[frame, side] = tracked
                flowed.append([frame + 1, side + 1])
        if 0 < frame_count - 1 - valid[-1] <= 16:
            for frame in range(int(valid[-1]) + 1, frame_count):
                tracked = track(frame - 1, frame, landmarks[frame - 1, side])
                if tracked is None:
                    break
                landmarks[frame, side] = tracked
                flowed.append([frame + 1, side + 1])
    write_json(
        work / "rgb_tracking.json",
        {
            "flow_recovered_boundary_frames": flowed,
            "maximum_boundary_gap": 16,
            "forward_backward_error_threshold_px": 2,
        },
    )
    np.save(work / "rgb_hand_landmarks.npy", landmarks)
    landmark_missing_frames = {
        side: (
            np.flatnonzero(~np.isfinite(landmarks[:, index]).all(axis=(1, 2))) + 1
        ).tolist()
        for index, side in enumerate(["left", "right"])
    }
    missing_landmarks = potential_missing_landmark_runs(obs, landmarks)
    if missing_landmarks:
        write_json(
            work / "quality_gate.json",
            {
                "status": "needs_review",
                "stage": "RGB_hand_preflight",
                "reasons": [
                    "annotated in-frame hand has missing RGB landmarks; visual review required"
                ],
                "detected_frame_fraction": detected_fraction,
                "rgb_crop_recoveries": len(crop_records),
                "potential_missing_landmark_runs": missing_landmarks,
                "rgb_missing_landmark_frames": landmark_missing_frames,
                "depth_and_segmentation_run": False,
                "independent_ground_truth": False,
                "pixel_exact_reconstruction_certified": False,
            },
        )
        raise ValueError("QUALITY_REVIEW: missing in-frame RGB hand landmarks")
    seed_frames = sorted(set(range(0, frame_count, 8)) | {frame_count - 1})
    empty_two_hand_seeds = [
        frame + 1
        for frame in seed_frames
        if not np.isfinite(landmarks[frame, 0]).all()
        and (not np.isfinite(landmarks[frame, 1]).all())
    ]
    if empty_two_hand_seeds:
        write_json(
            work / "quality_gate.json",
            {
                "status": "needs_review",
                "stage": "RGB_empty_seed_preflight",
                "reasons": ["both RGB hand tracks missing at a SAM conditioning frame"],
                "empty_two_hand_seed_frames": empty_two_hand_seeds,
                "rgb_missing_landmark_frames": landmark_missing_frames,
                "detected_frame_fraction": detected_fraction,
                "depth_and_segmentation_run": False,
                "independent_ground_truth": False,
                "pixel_exact_reconstruction_certified": False,
            },
        )
        raise ValueError(
            "QUALITY_REVIEW: empty two-hand SAM seed from missing RGB localization"
        )
    limit = int(
        os.environ.get(
            "EGODEX_MODEL_JOBS_PER_GPU", load_config().generation["model_jobs_per_gpu"]
        )
    )
    # CPU RGB preflight runs before claiming scarce CUDA inference capacity.
    with acquire_gpu_slot("model", limit):
        depth_model = DepthAnythingV2(
            encoder="vitl", features=256, out_channels=[256, 512, 1024, 1024]
        )
        depth_model.load_state_dict(
            torch.load(
                ROOT / "assets/models/depth_anything_v2_vitl.pth",
                map_location="cpu",
                weights_only=True,
                mmap=True,
            ),
            assign=True,
        )
        depth_model = depth_model.cuda().eval()
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.float16):
            for frame in range(1, frame_count + 1):
                path = work / "depth" / f"{frame:04d}.npy"
                if not path.exists():
                    d = depth_model.infer_image(
                        read_image(work / "reference" / f"{frame:04d}.png"),
                        input_size=518,
                    ).astype(np.float32)
                    if not np.isfinite(d).all():
                        raise ValueError("Nonfinite depth")
                    np.save(path, d)
                if frame % 20 == 0:
                    print(f"depth {frame}/{frame_count}", flush=True)
        del depth_model
        gc.collect()
        torch.cuda.empty_cache()
        sam = SAM2ImagePredictor(
            build_sam2(
                "configs/sam2.1/sam2.1_hiera_t.yaml",
                str(ROOT / "assets/models/sam2.1_hiera_tiny.pt"),
                device="cuda",
                apply_postprocessing=False,
            )
        )
        yy, xx = np.mgrid[:h, :w]
        xy = np.stack([xx, yy], -1)
        seeds = []
        scores = []
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            for frame in seed_frames:
                rgb = read_image(work / "reference" / f"{frame + 1:04d}.png")
                sam.set_image(cv2.cvtColor(rgb, cv2.COLOR_BGR2RGB))
                for side in range(2):
                    points = landmarks[frame, side]
                    if not np.isfinite(points).all():
                        seeds.append((frame, side + 1, np.zeros((h, w), bool)))
                        continue
                    wrist = points[0]
                    palm = points[[5, 9, 13, 17]].mean(0)
                    axis = palm - wrist
                    box = np.r_[
                        np.maximum(points.min(0) - 12, 0),
                        np.minimum(points.max(0) + 12, [w - 1, h - 1]),
                    ]
                    prompts = np.stack(
                        [
                            palm,
                            (palm + wrist) / 2,
                            wrist - axis * 0.7,
                            wrist - axis * 1.5,
                        ]
                    )
                    masks, quality, _ = sam.predict(
                        point_coords=prompts,
                        point_labels=np.array([1, 1, 0, 0]),
                        box=box,
                        multimask_output=True,
                    )
                    choice = int(np.argmax(quality))
                    mask = masks[choice].astype(bool)
                    mask &= np.sum((xy - wrist) * axis, axis=-1) >= 0
                    seeds.append((frame, side + 1, mask))
                    scores.append(float(quality[choice]))
        del sam
        gc.collect()
        torch.cuda.empty_cache()
        if not scores or np.quantile(scores, 0.1) < 0.7:
            write_json(
                work / "quality_gate.json",
                {
                    "status": "needs_review",
                    "reason": "low SAM seed confidence",
                    "scores": scores,
                },
            )
            raise ValueError("QUALITY_REVIEW: low SAM seed confidence")
        predictor = build_sam2_video_predictor(
            "configs/sam2.1/sam2.1_hiera_t.yaml",
            str(ROOT / "assets/models/sam2.1_hiera_tiny.pt"),
            device="cuda",
            apply_postprocessing=False,
        )
        areas = []
        missing = []
        detached_records = []
        retained_records = []
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            state = predictor.init_state(
                str(work / "tracking_input"),
                offload_video_to_cpu=True,
                offload_state_to_cpu=True,
            )
            for frame, side, mask in seeds:
                predictor.add_new_mask(state, frame_idx=frame, obj_id=side, mask=mask)
            for index, ids, logits in predictor.propagate_in_video(state):
                score = logits[:, 0].float().cpu().numpy()
                labels = np.where(
                    score.max(0) > 0, np.array(ids, dtype=np.uint8)[score.argmax(0)], 0
                ).astype(np.uint8)
                detached = np.zeros_like(labels)
                detached_sides = []
                for side in range(2):
                    points = landmarks[index, side]
                    if not np.isfinite(points).all():
                        if np.count_nonzero(labels == side + 1) > 500:
                            missing.append([int(index + 1), side + 1])
                        continue
                    wrist = points[0]
                    palm = points[[5, 9, 13, 17]].mean(0)
                    axis = palm - wrist
                    labels[
                        (labels == side + 1)
                        & (np.sum((xy - wrist) * axis, axis=-1) < 0)
                    ] = 0
                    n, components, stats, _ = cv2.connectedComponentsWithStats(
                        (labels == side + 1).astype(np.uint8), 8
                    )
                    if n > 1:
                        largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
                        removed = (labels == side + 1) & (components != largest)
                        detached[removed] = side + 1
                        if removed.any():
                            detached_sides.append(
                                {
                                    "side": side + 1,
                                    "removed_pixels": int(removed.sum()),
                                    "components": [
                                        {
                                            "pixels": int(stats[c, cv2.CC_STAT_AREA]),
                                            "bbox_xywh": stats[c, :4].tolist(),
                                        }
                                        for c in range(1, n)
                                        if c != largest
                                    ],
                                }
                            )
                        labels[removed] = 0
                if any(
                    (
                        c["pixels"] >= COMPONENT_THRESHOLDS["minimum_pixels"]
                        for s in detached_sides
                        for c in s["components"]
                    )
                ):
                    rgb = read_image(work / "reference" / f"{index + 1:04d}.png")
                    labels, retained, component_checks = retain_supported_components(
                        rgb, labels, detached, landmarks[index]
                    )
                    if retained.any():
                        retained_dir = work / "retained_component_evidence"
                        retained_dir.mkdir(exist_ok=True)
                        retained_records.append(
                            {
                                "frame": int(index + 1),
                                "retained_pixels": int((retained > 0).sum()),
                                "components": component_checks,
                            }
                        )
                        detached[retained > 0] = 0
                        detached_sides = []
                        for identity in [1, 2]:
                            n, components, stats, _ = cv2.connectedComponentsWithStats(
                                (detached == identity).astype(np.uint8), 8
                            )
                            if n > 1:
                                detached_sides.append(
                                    {
                                        "side": identity,
                                        "removed_pixels": int(
                                            (detached == identity).sum()
                                        ),
                                        "components": [
                                            {
                                                "pixels": int(stats[c, 4]),
                                                "bbox_xywh": stats[c, :4].tolist(),
                                            }
                                            for c in range(1, n)
                                        ],
                                    }
                                )
                if detached_sides:
                    evidence_dir = work / "detached_component_evidence"
                    evidence_dir.mkdir(exist_ok=True)
                    detached_records.append(
                        {"frame": int(index + 1), "sides": detached_sides}
                    )
                write_image(work / "labels" / f"{index + 1:04d}.png", labels)
                areas.append([int((labels == 1).sum()), int((labels == 2).sum())])
        evidence_dir = work / "detached_component_evidence"
        evidence_dir.mkdir(exist_ok=True)
        write_json(
            evidence_dir / "report.json",
            {
                "frames_checked": frame_count,
                "records": detached_records,
                "scope": "Actual propagation components still removed after wrist clipping and conservative RGB-supported island retention. PNG values are 0/background, 1/left, 2/right. Removed evidence never overlaps final automatic labels.",
            },
        )
        retained_dir = work / "retained_component_evidence"
        retained_dir.mkdir(exist_ok=True)
        write_json(
            retained_dir / "report.json",
            {
                "frames_checked": frame_count,
                "thresholds": COMPONENT_THRESHOLDS,
                "records": retained_records,
                "scope": "Existing SAM pixels preserved beyond the largest component. No new pixel inference, label reassignment or automatic acceptance; normal quality gates and visual review still apply.",
            },
        )
        areas = np.asarray(areas)
        reasons = []
        if missing:
            reasons.append("unresolved wrist localization")
        if (areas.sum(1) < 500).any():
            reasons.append("missing or too-small hands")
        if (areas.sum(1) > w * h * 0.4).any():
            reasons.append("implausibly large hand mask")
        ratio = (areas[1:].sum(1) + 100) / (areas[:-1].sum(1) + 100)
        if ((ratio > 2.5) | (ratio < 0.4)).any():
            reasons.append("abrupt mask area change")
        potential_missing = potential_missing_hand_runs(obs, areas)
        if potential_missing:
            reasons.append(
                "annotated in-frame hand has near-empty mask; visual review required"
            )
        observed_presence = audit_observed_presence(areas, landmarks)
        if observed_presence["requires_review"]:
            reasons.append(
                "in-frame RGB hand landmarks but empty same-side mask; visual review required"
            )
        temporal = audit_temporal_masks(
            work / "labels", work / "temporal_mask_audit", work / "reference"
        )
        if temporal["requires_review"]:
            reasons.append(
                "isolated hand mask relocation or collapse; visual review required"
            )
        boundary = audit_boundary_masks(
            work / "labels", work / "boundary_mask_audit.json"
        )
        if boundary["requires_review"]:
            reasons.append(
                "hand mask disappears at clip boundary; visual review required"
            )
        partial_endpoint = audit_endpoint_masks(
            work / "labels", work / "partial_endpoint_mask_audit.json"
        )
        if partial_endpoint["requires_review"]:
            reasons.append(
                "hand mask partially collapses at clip boundary; visual review required"
            )
        spatial = audit_spatial_masks(
            work / "labels", landmarks, work / "spatial_mask_audit.json"
        )
        if spatial["requires_review"]:
            reasons.append(
                "hand mask far from same-frame RGB landmarks; visual review required"
            )
        report = {
            "status": "needs_review" if reasons else "automatic_checks_passed",
            "reasons": reasons,
            "detected_frame_fraction": detected_fraction,
            "rgb_crop_recoveries": len(crop_records),
            "seed_score_p10": float(np.quantile(scores, 0.1)),
            "mask_areas": areas.tolist(),
            "unresolved_wrists": missing,
            "rgb_missing_landmark_frames": landmark_missing_frames,
            "potential_missing_hand_runs": potential_missing,
            "observed_hand_mask_presence": observed_presence,
            "supported_island_retention": {
                "thresholds": COMPONENT_THRESHOLDS,
                "frames_with_retained_components": len(retained_records),
                "retained_pixels_total": sum(
                    (r["retained_pixels"] for r in retained_records)
                ),
                "evidence": "retained_component_evidence/report.json",
                "visual_review_required": True,
            },
            "empty_two_hand_seed_preflight": {
                "checked_frames": [i + 1 for i in seed_frames],
                "empty_two_hand_seed_frames": empty_two_hand_seeds,
            },
            "temporal_mask_jumps": {
                k: temporal[k]
                for k in [
                    "status",
                    "requires_review",
                    "thresholds",
                    "frames_checked",
                    "alerts",
                ]
            },
            "boundary_mask_audit": {
                k: boundary[k]
                for k in [
                    "status",
                    "requires_review",
                    "thresholds",
                    "frames_checked",
                    "alerts",
                ]
            },
            "partial_endpoint_mask_audit": {
                k: partial_endpoint[k]
                for k in [
                    "status",
                    "requires_review",
                    "thresholds",
                    "frames_checked",
                    "alerts",
                ]
            },
            "spatial_mask_audit": {
                k: spatial[k]
                for k in ["status", "requires_review", "thresholds", "alerts"]
            },
            "independent_ground_truth": False,
            "pixel_exact_reconstruction_certified": False,
            "standard": "same depth model, camera projection, white material and frame sampling as accepted sample; RGB-derived automatic masks require visual QC",
        }
        write_json(work / "quality_gate.json", report)
        if reasons:
            raise ValueError("QUALITY_REVIEW: " + ", ".join(reasons))
        coverage = audit_coverage(work, adaptive_overreach=True)
        report["secondary_RGB_coverage"] = {
            k: coverage[k]
            for k in [
                "status",
                "requires_review",
                "checked_frames",
                "minimum_distinct_alert_frames",
                "alerts",
                "overreach_alerts",
                "overreach_thresholds",
                "adaptive_overreach_enabled",
                "additional_neighbor_frames",
                "strong_single_omission_alerts",
                "strong_single_omission_thresholds",
            ]
        }
        if coverage["requires_review"]:
            report["status"] = "needs_review"
            report["reasons"].append(
                "secondary RGB model indicates hand omission or mask overreach"
            )
        write_json(work / "quality_gate.json", report)
        if coverage["requires_review"]:
            raise ValueError(
                "QUALITY_REVIEW: secondary RGB model indicates hand omission or mask overreach"
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", required=True)
    args = parser.parse_args()
    # Exit while an exception still owns its tensors and traceback: dropping
    # those references first can itself trigger slow native-library teardown.
    try:
        build_inputs((ROOT / args.work).resolve())
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
