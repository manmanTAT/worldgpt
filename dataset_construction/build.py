"""Run one or all WorldGPT dataset construction pipelines."""
import argparse
from pathlib import Path
import json
import os
import shutil
import sys
import subprocess

from common import dataset

ROOT = Path(__file__).resolve().parent
MODULES = ("text", "finger", "consistency")


def config_path(value):
    path = Path(value).expanduser()
    return path.resolve() if path.is_absolute() else (ROOT / path).resolve()


def executable(value):
    found = shutil.which(value) if os.sep not in value else None
    if found:
        return found
    path = config_path(value)
    if path.is_file() and os.access(path, os.X_OK):
        return str(path)
    raise FileNotFoundError(value)


def load_config(path):
    config = json.loads(path.read_text(encoding="utf8"))
    for key in ("scene_library", "static_assets", "dynamic_assets"):
        config[key] = config_path(config[key])
    if not config["native_dataset"]:
        raise ValueError("Set native_dataset to the existing frozen release directory.")
    config["native_dataset"] = config_path(config["native_dataset"])
    for key in ("blender", "ffmpeg"):
        config[key] = executable(config[key])
    if config.get("finger_python"):
        config["finger_python"] = executable(config["finger_python"])
    if config.get("finger_blender"):
        config["finger_blender"] = executable(config["finger_blender"])
    if config.get("finger_python_deps"):
        config["finger_python_deps"] = str(config_path(config["finger_python_deps"]))
    config["blender_library_dirs"] = [
        str(config_path(folder)) for folder in config.get("blender_library_dirs", [])
    ]
    config["asset_remap"] = {
        old: str(config_path(new)) for old, new in config.get("asset_remap", {}).items()
    }
    return config


def environment(config, module=None):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.update(WORLDGPT_SCENES=str(config["scene_library"]),
               WORLDGPT_STATIC_ASSETS=str(config["static_assets"]),
               WORLDGPT_DYNAMIC_ASSETS=str(config["dynamic_assets"]),
               WORLDGPT_FFMPEG=config["ffmpeg"],
               WORLDGPT_ASSET_REMAP=json.dumps(config.get("asset_remap", {})))
    # Blender extensions are built for its embedded Python, not the hand interpreter.
    if module != "finger" and config.get("blender_python_deps"):
        deps = str(config_path(config["blender_python_deps"]))
        env["WORLDGPT_PYTHON_DEPS"] = deps
        env["PYTHONPATH"] = deps + os.pathsep + env.get("PYTHONPATH", "")
    libraries = config.get("blender_library_dirs", [])
    if libraries:
        env["LD_LIBRARY_PATH"] = os.pathsep.join([*libraries, env.get("LD_LIBRARY_PATH", "")])
    return env


def run(module, args, config, env):
    if module == "text":
        from text.build_dataset import build
    elif module == "finger":
        from finger.build_dataset import build
    else:
        from consistency.build_dataset import build
    build(args, config, env)


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("inspect", "pack", "test"):
        command = sys.argv.pop(1)
        if command == "inspect":
            dataset.main()
        elif command == "pack":
            from common import pack_release
            pack_release.main()
        else:
            subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", str(ROOT / "common/tests"), "-v"], cwd=ROOT, check=True)
        return
    parser = argparse.ArgumentParser(description=__doc__, epilog="Other commands: inspect, pack, test")
    parser.add_argument("module", choices=(*MODULES, "all"))
    parser.add_argument("--check", action="store_true", help="Inspect inputs without rendering.")
    local_config = ROOT / "common/build.local.json"
    parser.add_argument("--config", type=Path,
                        default=local_config if local_config.is_file() else ROOT / "common/build_config.json")
    parser.add_argument("--output", type=Path, help="New output directory for generated videos.")
    parser.add_argument("--gpus", default="0", help="Comma-separated assigned CUDA device IDs.")
    parser.add_argument("--limit", type=int, help="Small test run per construction module.")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if not args.check and args.output is None:
        parser.error("--output is required when generating data")
    args.devices = [int(v) for v in args.gpus.split(",")]
    if any(v < 0 for v in args.devices) or len(set(args.devices)) != len(args.devices):
        parser.error("Specify distinct nonnegative GPU indices.")
    config = load_config(args.config)
    if args.output:
        args.output = args.output.resolve()
        source = config["native_dataset"]
        if args.output == source or args.output.is_relative_to(source) or source.is_relative_to(args.output):
            parser.error("Choose an output directory separate from the native release.")
        args.output.mkdir(parents=True, exist_ok=True)
    dataset.check()
    for module in MODULES if args.module == "all" else (args.module,):
        print(f"{'CHECK' if args.check else 'BUILD'} {module}", flush=True)
        run(module, args, config, environment(config, module))


if __name__ == "__main__":
    main()
