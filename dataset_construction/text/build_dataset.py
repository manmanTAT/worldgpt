"""Construct lettering variants from mother scenes, with recorded merged-project replay."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from common import dataset

ROOT = Path(__file__).resolve().parent
VARIANTS = ROOT / "variants"
SPECIAL_LAYOUTS = {"laundry", "bookshop", "office", "home_dining", "kitchen"}


def normalized_library(config):
    content = (ROOT / "data/mothers.json").read_text(encoding="utf8")
    content = content.replace("__WORLDGPT_ROOT__/scene_library", str(config["scene_library"]))
    records = json.loads(content)
    if len(records) != 101:
        raise ValueError("Incomplete mother scene catalog")
    return records


def run_blender(config, env, gpu, script, arguments, log):
    command = [config["blender"], "--disable-autoexec", "-b", "-t", "4",
               "--python-exit-code", "1", "--python", str(script), "--", *map(str, arguments)]
    with log.open("ab") as file:
        subprocess.run(command, env=dict(env, CUDA_VISIBLE_DEVICES=str(gpu)),
                       stdout=file, stderr=subprocess.STDOUT, check=True)


def encode(config, frame_dir, target):
    if sorted(x.name for x in frame_dir.glob("*.png")) != [f"{i:04d}.png" for i in range(1, 82)]:
        raise ValueError(f"Incomplete rendering: {frame_dir}")
    subprocess.run([config["ffmpeg"], "-nostdin", "-v", "error", "-y", "-framerate", "16",
                    "-start_number", "1", "-i", str(frame_dir / "%04d.png"), "-frames:v", "81",
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(target)],
                   check=True)
    if not target.is_file() or not target.stat().st_size:
        raise RuntimeError(f"No encoded output: {target}")


def build(args, config, env):
    library = normalized_library(config)
    rows = [row for identity, row in dataset.records() if identity[0] == "text"]
    if args.limit:
        rows = rows[:args.limit]
    native = config["native_dataset"] / "sample_576"
    merged = native / "blender"
    if not (config["scene_library"] / "fonts").is_dir():
        raise FileNotFoundError("Missing handwriting fonts")
    absent = [scene for scene, entry in library.items() if not Path(entry["entry"]["blend"]).is_file()]
    if absent:
        raise FileNotFoundError(f"Missing mother scenes: {absent}")
    missing = [r["id"] for r in rows if not (merged / (r["id"] + ".blend")).is_file()]
    print(f"Text inputs: {len(library)} mothers; {len(rows) - len(missing)}/{len(rows)} merged projects", flush=True)
    if missing:
        raise FileNotFoundError(f"Complete single-file merging first: {len(missing)} missing")
    if args.check:
        return

    output = args.output / "text"
    state = args.output / ".work/text"
    state.mkdir(parents=True, exist_ok=True)
    normalized_path = state / "normalized_library.json"
    normalized_path.write_text(json.dumps(library, ensure_ascii=False), encoding="utf8")
    env = dict(env, WORLDGPT_TEXT_LIBRARY=str(normalized_path))
    subprocess.run([sys.executable, str(VARIANTS / "font_coverage.py")], env=env, check=True)

    def sample(row, gpu):
        key, split = row["id"], row["split"]
        work = state / key
        work.mkdir(exist_ok=True)
        report = output / split / "construction" / (key + ".json")
        final = {track: output / split / track / (key + ".mp4") for track in ("grain", "white")}
        if report.is_file() and all(p.is_file() and p.stat().st_size for p in final.values()):
            return
        # These source layouts were adjusted by historical code that did not survive.
        use_saved = row["original"] or row["scene"] in SPECIAL_LAYOUTS
        reason = "source lettering" if row["original"] else "historical layout adjustment" if use_saved else None
        videos = {}
        if not use_saved:
            fresh = work / "variant"
            fresh.mkdir(exist_ok=True)
            job = dict(id=key, scene=row["scene"], scene_id=key.split("_")[0],
                       index=int(key.split("_")[1]), text=row["ordinal"], seed=row["seed"],
                       appearance=int(row["branch"] == "appearance_text"), branch=row["branch"],
                       original=False, render_spec=dict(width=576, height=320, fps=16, frames=81))
            (fresh / "job.json").write_text(json.dumps(job), encoding="utf8")
            try:
                run_blender(config, env, gpu, VARIANTS / "build_variant.py", [fresh / "job.json"], work / "build.log")
                run_blender(config, env, gpu, VARIANTS / "render_variant.py", [fresh, "full"], work / "render.log")
                run_blender(config, env, gpu, VARIANTS / "validate_variant.py", [fresh, "full"], work / "validation.log")
                videos = {track: fresh / "full" / (track + ".mp4") for track in final}
            except (subprocess.CalledProcessError, OSError, ValueError) as error:
                use_saved = True
                reason = f"Original variant reconstruction failed; see work logs ({type(error).__name__})"
        if use_saved:
            # Frozen inputs are always the merged GRAIN/WHITE project. Never replay a split pair.
            replay = work / "replay"
            replay.mkdir(exist_ok=True)
            for track in final:
                run_blender(config, env, gpu, ROOT / "render_saved.py",
                            [merged / (key + ".blend"), track, replay / track], work / "replay.log")
                videos[track] = replay / (track + ".mp4")
                encode(config, replay / track, videos[track])
        for track, destination in final.items():
            destination.parent.mkdir(parents=True, exist_ok=True)
            source = videos[track]
            if not source.is_file() or not source.stat().st_size:
                raise FileNotFoundError(source)
            if destination.exists():
                if destination.read_bytes() != source.read_bytes():
                    raise FileExistsError(f"Output differs: {destination}")
            else:
                source.replace(destination)
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(dict(id=key, scene=row["scene"],
                          method="merged_project_replay" if use_saved else "mother_scene_variant",
                          reason=reason), ensure_ascii=False, indent=2), encoding="utf8")
        for temporary in (work / "variant", work / "replay"):
            if temporary.is_dir():
                shutil.rmtree(temporary)
        print(f"TEXT {split}/{key} {'replay' if use_saved else 'fresh'}", flush=True)

    def lane(gpu, group):
        for row in group:
            sample(row, gpu)

    with ThreadPoolExecutor(max_workers=len(args.devices)) as executor:
        futures = [executor.submit(lane, gpu, rows[i::len(args.devices)]) for i, gpu in enumerate(args.devices)]
        for future in futures:
            future.result()
