#!/usr/bin/env python3
"""Encode ONLY text and finger clips from the two requested train directories.

Outputs one training-ready .pt per clip under the configured train/encoded_clips.
Eight GPU workers share a queue; each loads the model once, then claims clips
until the queue is empty. Existing .pt files are skipped on reruns.
"""
import argparse
import gc
from itertools import zip_longest
import json
import multiprocessing as mp
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_paths import ROOT as TRAIN, TEXT_TRAIN as TEXT, FINGER_TRAIN as FINGER, REPO
OUTPUT = TRAIN / "encoded_clips"
PYTHON_GPUS = "0,1,2,3,4,5,6,7"
COUNT, WIDTH, HEIGHT = 81, 576, 320
PROMPTS = {
    "text": (
        "A video of a scene with signs and text. Preserve the visible lettering "
        "and scene structure. Preserve the appearance shown in the reference "
        "image and follow the motion in the control video."
    ),
    "finger": (
        "A natural video of hands performing an action. Preserve the appearance "
        "shown in the reference image and follow the motion in the control video."
    ),
}
SHARED_KEYS = {
    "input_latents", "y", "reference_latents", "clip_feature",
    "height", "width", "num_frames", "cfg_scale", "cfg_merge",
    "use_gradient_checkpointing", "use_gradient_checkpointing_offload",
}


def discover():
    clips = {}
    for category, root in (("text", TEXT), ("finger", FINGER)):
        grains = {path.stem for path in (root / "grain").glob("*.mp4")}
        whites = {path.stem for path in (root / "white").glob("*.mp4")}
        masks = {path.name for path in (root / "mask").iterdir() if path.is_dir()}
        if grains != whites or grains != masks:
            raise RuntimeError(
                f"{category} train files disagree: grain={len(grains)} "
                f"white={len(whites)} mask={len(masks)} "
                f"missing_white={sorted(grains-whites)[:5]} "
                f"missing_mask={sorted(grains-masks)[:5]}"
            )
        for stem in sorted(grains):
            clip_id = f"{category}_{stem}"
            mask = root / "mask" / stem
            if category == "finger":
                mask = mask / "union"
            clips[clip_id] = (category, str(root / "grain" / f"{stem}.mp4"),
                              str(root / "white" / f"{stem}.mp4"), str(mask))
    return clips


def model_paths():
    models = REPO / "models"
    high = sorted((models / "PAI/Wan2.2-Fun-A14B-Control/high_noise_model")
                  .glob("diffusion_pytorch_model*.safetensors"))
    shared = models / "DiffSynth-Studio/Wan-Series-Converted-Safetensors"
    text = shared / "models_t5_umt5-xxl-enc-bf16.safetensors"
    vae = shared / "Wan2.1_VAE.safetensors"
    tokenizer = models / "Wan-AI/Wan2.1-T2V-1.3B/google/umt5-xxl"
    if not high or not text.is_file() or not vae.is_file() or not tokenizer.is_dir():
        raise FileNotFoundError("Wan model, text encoder, VAE, or tokenizer is missing")
    files = [[str(path) for path in high] if len(high) > 1 else str(high[0]),
             str(text), str(vae)]
    return files, str(tokenizer)


def cpu(value):
    import torch
    if isinstance(value, torch.Tensor):
        return value.detach().cpu()
    if isinstance(value, dict):
        return {key: cpu(item) for key, item in value.items()}
    return value


def read_video(path):
    import av
    frames = []
    with av.open(path) as container:
        for frame in container.decode(video=0):
            image = frame.to_image().convert("RGB")
            if image.size != (WIDTH, HEIGHT):
                raise ValueError(f"{path}: frame size {image.size}")
            frames.append(image)
    if len(frames) != COUNT:
        raise ValueError(f"{path}: expected {COUNT} frames, got {len(frames)}")
    return frames


def latent_mask(folder):
    import numpy as np
    from PIL import Image
    import torch
    import torch.nn.functional as F
    masks = []
    for frame in range(1, COUNT + 1):
        path = Path(folder) / f"{frame:04d}.png"
        with Image.open(path) as image:
            if image.size != (WIDTH, HEIGHT):
                raise ValueError(f"{path}: mask size {image.size}")
            masks.append(np.asarray(image.convert("L")) < 128)
    tensor = torch.from_numpy(np.stack(masks)).float()[None, None]
    return torch.cat([
        F.max_pool3d(tensor[:, :, :1], (1, 8, 8), (1, 8, 8)),
        F.max_pool3d(tensor[:, :, 1:], (4, 8, 8), (4, 8, 8)),
    ], dim=2).bool()


def make_module():
    import torch
    sys.path.insert(0, str(REPO))
    sys.path.insert(0, str(REPO / "examples/wanvideo/model_training"))
    from train import WanTrainingModule
    files, tokenizer = model_paths()
    module = WanTrainingModule(
        model_paths=json.dumps(files), tokenizer_path=tokenizer,
        lora_base_model="dit", extra_inputs="control_video,reference_image",
        task="sft:data_process", device="cpu", use_gradient_checkpointing=True,
    )
    pipe = module.pipe
    pipe.device = "cuda"
    pipe.vae.to("cuda").eval().requires_grad_(False)
    pipe.text_encoder.to("cuda").eval().requires_grad_(False)
    if pipe.image_encoder is not None:
        pipe.image_encoder.to("cuda").eval().requires_grad_(False)
    return module


def encode_one(module, clip_id, item):
    import torch
    category, grain_path, white_path, mask_dir = item
    destination = OUTPUT / f"{clip_id}.pt"
    if destination.exists():
        return "reuse"
    started = time.monotonic()
    grain = read_video(grain_path)
    white = read_video(white_path)
    with torch.no_grad():
        shared, positive, _ = module(dict(
            video=grain, control_video=white,
            reference_image=[grain[0]], prompt=PROMPTS[category]
        ))
    shared = {key: cpu(value) for key, value in shared.items()
              if key in SHARED_KEYS}
    context = cpu(positive["context"])
    mask = latent_mask(mask_dir)
    if not SHARED_KEYS.issubset(shared):
        raise ValueError(f"{clip_id}: missing {SHARED_KEYS - shared.keys()}")
    if tuple(shared["input_latents"].shape) != (1, 16, 21, 40, 72):
        raise ValueError(f"{clip_id}: target latent shape")
    if tuple(mask.shape) != (1, 1, 21, 40, 72):
        raise ValueError(f"{clip_id}: mask shape")
    result = {
        "shared": shared,
        "pos": {"context": context},
        "loss_mask": mask,
        "meta": {
            "clip": clip_id, "category": category,
            "prompt": PROMPTS[category],
            "schema": "worldgpt_v1_clip_cache",
            "latent_mask_mean": float(mask.float().mean()),
        },
    }
    pending = OUTPUT / f".{clip_id}.{os.getpid()}.pending.pt"
    try:
        torch.save(result, pending)
        pending.replace(destination)
    finally:
        pending.unlink(missing_ok=True)
    print(f"CLIP_READY {clip_id} seconds={time.monotonic()-started:.1f}", flush=True)
    return "encoded"


def worker(gpu, jobs, clips):
    os.environ["CUDA_VISIBLE_DEVICES"] = gpu
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    os.environ["DIFFSYNTH_SKIP_DOWNLOAD"] = "True"
    import torch
    torch.set_num_threads(4)
    if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
        raise RuntimeError(f"GPU {gpu} is unavailable")
    print(f"GPU {gpu} LOADING MODEL", flush=True)
    module = make_module()
    print(f"GPU {gpu} READY", flush=True)
    count = 0
    while True:
        clip_id = jobs.get()
        if clip_id is None:
            break
        try:
            encode_one(module, clip_id, clips[clip_id])
        except Exception as error:
            print(f"CLIP_FAILED {clip_id} GPU={gpu} error={error!r}", flush=True)
        count += 1
        if count % 20 == 0:
            gc.collect()
            torch.cuda.empty_cache()
            print(f"GPU {gpu} PROGRESS {count}", flush=True)
    print(f"GPU {gpu} DONE {count}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", help="comma-separated clip IDs for a small run")
    parser.add_argument("--gpus", default=PYTHON_GPUS,
                        help=f"physical GPU IDs; default: {PYTHON_GPUS}")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    clips = discover()
    ids = sorted(clips)
    if args.ids:
        ids = list(dict.fromkeys(args.ids.split(",")))
        unknown = [clip_id for clip_id in ids if clip_id not in clips]
        if unknown:
            parser.error(f"IDs outside the two train directories: {unknown[:5]}")
    else:
        text_ids = [cid for cid in ids if cid.startswith("text_")]
        finger_ids = [cid for cid in ids if cid.startswith("finger_")]
        ids = [cid for pair in zip_longest(text_ids, finger_ids)
               for cid in pair if cid is not None]
    gpus = [gpu.strip() for gpu in args.gpus.split(",")]
    if not gpus or len(set(gpus)) != len(gpus) or any(not gpu.isdecimal() for gpu in gpus):
        parser.error("--gpus must be distinct comma-separated GPU indices")
    existing = [clip_id for clip_id in ids if (OUTPUT / f"{clip_id}.pt").is_file()]
    existing_set = set(existing)
    pending = [clip_id for clip_id in ids if clip_id not in existing_set]
    print(f"CLIPS total={len(ids)} existing={len(existing)} pending={len(pending)} "
          f"GPUs={','.join(gpus)} sources={TEXT},{FINGER}", flush=True)
    if args.dry_run or not pending:
        return
    OUTPUT.mkdir(parents=True, exist_ok=True)
    context = mp.get_context("spawn")
    jobs = context.Queue()
    for clip_id in pending:
        jobs.put(clip_id)
    for _ in gpus:
        jobs.put(None)
    processes = [context.Process(target=worker, args=(gpu, jobs, clips))
                 for gpu in gpus]
    for process in processes:
        process.start()
    for process in processes:
        process.join()
    missing = [clip_id for clip_id in ids if not (OUTPUT / f"{clip_id}.pt").is_file()]
    report = {
        "requested": len(ids), "encoded": len(ids) - len(missing),
        "missing": missing, "worker_exit_codes": [p.exitcode for p in processes],
        "sources": [str(TEXT), str(FINGER)],
    }
    report_dir = TRAIN / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    temporary = report_dir / ".clip_encode_report.pending.json"
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temporary.replace(report_dir / "clip_encode_report.json")
    print(f"CLIP_BATCH_DONE encoded={report['encoded']}/{len(ids)} "
          f"missing={len(missing)}", flush=True)
    if missing or any(code != 0 for code in report["worker_exit_codes"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
