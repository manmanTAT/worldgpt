"""Reproduce paired views from saved scene geometry and accepted camera tracks."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil

from common import dataset
from . import rerender


def build(args, config, env):
    release = dataset.frozen()
    for kind in ("static", "dynamic"):
        source = config["native_dataset"] / "consistency" / kind
        cfg = {
            "source_root": str(source),
            "assets_root": str(config[kind + "_assets"]),
            "blender": config["blender"], "ffmpeg": config["ffmpeg"],
            "subset": kind,
        }
        rows = [(split, key) for split in ("train", "eval") for key in release[split][kind]]
        if args.limit:
            rows = rows[:args.limit]
        rerender.check_inputs(cfg, rows)
        if args.check:
            continue
        output = args.output / "consistency" / kind
        scratch = args.output / ".work/consistency" / kind
        scratch.mkdir(parents=True, exist_ok=True)

        def lane(gpu, group):
            for split, key in group:
                destination = output / split / key
                paths = dataset.tracks(kind, key)
                # tracks() includes the sample directory in its relative names.
                videos = [Path(path).relative_to(key) for path in paths]
                receipt = destination / "construction.json"
                if receipt.is_file() and all((destination / name).is_file() and
                                              (destination / name).stat().st_size for name in videos):
                    continue
                rerender.render_one(cfg, split, key, scratch, gpu, env, "CUDA")
                work = scratch / split / key
                for name in videos:
                    target = destination / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    origin = work / name
                    if target.exists():
                        if target.read_bytes() != origin.read_bytes():
                            raise FileExistsError(target)
                    else:
                        origin.replace(target)
                receipt.write_text(json.dumps({"id": key, "method": "frozen_geometry_camera_replay",
                                               "tracks": [str(x) for x in videos]}, indent=2), encoding="utf8")
                shutil.rmtree(work)
                print(f"{kind.upper()} {split}/{key}", flush=True)

        with ThreadPoolExecutor(max_workers=len(args.devices)) as executor:
            futures = [executor.submit(lane, gpu, rows[i::len(args.devices)]) for i, gpu in enumerate(args.devices)]
            for future in futures:
                future.result()
