"""Generate a fresh EgoDex reconstruction batch and publish train/eval video pairs."""
import json
import os
from pathlib import Path
import random
import subprocess

ROOT = Path(__file__).resolve().parent


def build(args, config, env):
    models = ROOT / "assets/models"
    weights = ["hand_landmarker.task", "sam2.1_hiera_tiny.pt", "depth_anything_v2_vitl.pth"]
    found = sum((models / name).is_file() for name in weights)
    print(f"Hand inputs: {found}/{len(weights)} core local model files; missing weights are downloaded by run.sh.",
          flush=True)
    if args.check:
        return
    count = args.limit or 10000
    eval_count = count // 10
    output = args.output / "finger"
    state = args.output / ".work/finger"
    state.mkdir(parents=True, exist_ok=True)
    final = state / "accepted"
    manifest_path = state / "split.json"
    if not manifest_path.exists():
        # One generation workspace owns the physical raw directory and its durable queue.
        options = state / "config.toml"
        options.write_text(f"""
[paths]
generated = {json.dumps(str(state / 'raw'))}
final = {json.dumps(str(final))}
blender = {json.dumps(config.get('finger_blender') or config['blender'])}
ffmpeg = {json.dumps(config['ffmpeg'])}

[generation]
gpus = {json.dumps(args.gpus)}
workers_per_gpu = 2
max_active = {max(1, 2 * len(args.devices))}
model_jobs_per_gpu = 2
render_jobs_per_gpu = 1
log_dir = {json.dumps(str(state / 'work/server/task_reports'))}

[pipeline]
final_count_target = {count}
""".strip() + "\n", encoding="utf8")
        finger_env = dict(env, EGODEX_CONFIG=str(options), WORLDGPT_VIDEO_ONLY="1",
                          EGODEX_WORK=str(state / "work"), EGODEX_OUTPUTS=str(state / "raw"))
        if config.get("finger_python"):
            finger_env["EGODEX_PYTHON"] = config["finger_python"]
        if config.get("finger_python_deps"):
            finger_env["PYTHONPATH"] = config["finger_python_deps"] + os.pathsep + finger_env.get("PYTHONPATH", "")
        import fcntl
        lock_path = ROOT / "work/generation.lock"
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with lock_path.open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            subprocess.run(["bash", str(ROOT / "run.sh"), "--target-count", str(count)],
                           cwd=ROOT, env=finger_env, check=True)
        ids = sorted(p.stem for p in (final / "grain").glob("*.mp4"))
        if len(ids) != count or set(ids) != {p.stem for p in (final / "white").glob("*.mp4")}:
            raise ValueError("The hand pipeline did not produce the requested number of paired clips")
        selected = list(ids)
        random.Random(20261109).shuffle(selected)
        evaluation = set(selected[:eval_count])
        numbers = {"train": 0, "eval": 0}
        rows = []
        for old in ids:
            split = "eval" if old in evaluation else "train"
            numbers[split] += 1
            rows.append(dict(source=old, split=split, id=f"{numbers[split]:04d}"))
        manifest_path.write_text(json.dumps(rows, indent=2), encoding="utf8")
    rows = json.loads(manifest_path.read_text(encoding="utf8"))
    if len(rows) != count:
        raise ValueError("This output already uses a different target count.")
    for row in rows:
        old, split, key = row["source"], row["split"], row["id"]
        for track in ("grain", "white"):
            source = final / track / (old + ".mp4")
            destination = output / split / track / (key + ".mp4")
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                if source.exists():
                    raise FileExistsError(f"Both source and destination exist: {destination}")
            elif source.is_file() and source.stat().st_size:
                source.replace(destination)
            else:
                raise FileNotFoundError(source)
        # Preserve source-episode/crop metadata for the newly generated split.
        original = final / "mask" / old / "metadata.json"
        record = output / split / "construction" / (key + ".json")
        record.parent.mkdir(parents=True, exist_ok=True)
        if not record.exists():
            data = json.loads(original.read_text(encoding="utf8"))
            data.update(new_id=key, new_split=split, method="fresh_egodex_reconstruction")
            record.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    print(f"HAND complete: {count-eval_count} train / {eval_count} eval", flush=True)
