#!/usr/bin/env python3
"""Batch re-render the frozen 6,313 static A/B scenes from their saved Blender files."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import uuid

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / 'data/split_manifest.json'
RENDERER = HERE / 'production/pilot_render.py'
SOURCE_FILES = ('geometry/scene.blend', 'geometry/cameras.npz', 'A/camera_A.json',
                'B/camera_B.json', 'anchor_revisit.json')
TRACKS = tuple((route, kind) for route in 'AB' for kind in ('color', 'white'))


def read_config(path):
    cfg = json.loads(path.read_text())
    for key in ('source_root', 'assets_root', 'blender', 'ffmpeg',
                'lease_tool', 'lease_root'):
        cfg[key] = str(Path(cfg[key]).expanduser().resolve())
    return cfg


def selected(manifest, split, only_id, limit):
    rows = [(section, name) for section in ('train', 'eval')
            if split in ('both', section) for name in manifest[section + '_ids']]
    if only_id:
        rows = [row for row in rows if row[1] == only_id]
        if len(rows) != 1:
            raise ValueError(f'ID is not in the selected split: {only_id}')
    if limit is not None:
        if limit < 1:
            raise ValueError('--limit must be positive')
        rows = rows[:limit]
    return rows


def check_inputs(cfg, rows):
    root = Path(cfg['source_root'])
    for key in ('assets_root', 'blender', 'ffmpeg', 'lease_tool', 'lease_root'):
        if not Path(cfg[key]).exists():
            raise FileNotFoundError(f'{key}: {cfg[key]}')
    if not RENDERER.is_file():
        raise FileNotFoundError(RENDERER)
    missing = []
    for split, name in rows:
        scene = root / split / name
        missing.extend(str(scene / rel) for rel in SOURCE_FILES if not (scene / rel).is_file())
        if len(missing) >= 10:
            break
    if missing:
        raise FileNotFoundError('Missing source files: ' + ', '.join(missing[:10]))
    print(f'SOURCE_CHECK_OK samples={len(rows)} train={sum(s == "train" for s, _ in rows)} '
          f'eval={sum(s == "eval" for s, _ in rows)}', flush=True)


def complete(directory):
    if not (directory / 'DONE.json').is_file():
        return False
    if any(not (directory / rel).is_file() for rel in SOURCE_FILES):
        return False
    if not (directory / 'render_timing.json').is_file():
        return False
    for route, kind in TRACKS:
        if not (directory / route / f'{route}_{kind}.mp4').is_file():
            return False
        frames = directory / route / f'render_{route}_{kind}'
        if any(not (frames / f'{frame:04d}.png').is_file() for frame in range(1, 82)):
            return False
    return True


def output_guard(cfg, output_root):
    source = Path(cfg['source_root'])
    output = output_root.resolve()
    if output == source or output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError('Output must be separate from the source dataset')
    if output == Path('/') or output == Path.home():
        raise ValueError('Choose a dedicated output directory')


def stage_source(cfg, split, name, output_root):
    source = Path(cfg['source_root']) / split / name
    dest = output_root / split / name
    marker = dest / 'source.json'
    identity = {'split': split, 'id': name, 'source': str(source.resolve()),
                'blend_bytes': (source / 'geometry/scene.blend').stat().st_size}
    if dest.exists():
        if not marker.is_file() or json.loads(marker.read_text()) != identity:
            raise RuntimeError(f'Unrecognized partial output: {dest}')
    else:
        dest.mkdir(parents=True)
        marker.write_text(json.dumps(identity, indent=2) + '\n')
    for rel in SOURCE_FILES:
        target = dest / rel
        original = source / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or target.stat().st_size != original.stat().st_size:
            pending = target.with_name(target.name + '.pending')
            shutil.copy2(original, pending)
            pending.replace(target)
    return dest


def environment(cfg):
    env = os.environ.copy()
    lib = [str(Path(item)) for item in cfg.get('blender_lib_dirs', [])]
    if env.get('LD_LIBRARY_PATH'):
        lib.append(env['LD_LIBRARY_PATH'])
    env['LD_LIBRARY_PATH'] = ':'.join(lib)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    return env


def render_one(cfg, split, name, output_root, gpu, env, device):
    dest = stage_source(cfg, split, name, output_root)
    if complete(dest):
        return name, 'skipped'
    logdir = output_root / 'logs'
    logdir.mkdir(exist_ok=True)
    logpath = logdir / f'{split}_{name}.log'
    blender = [cfg['blender'], '-b', str(dest / 'geometry/scene.blend'), '-t', '8',
               '--python-exit-code', '1', '--python', str(RENDERER), '--',
               str(dest), device, '96', '16']
    if device == 'CUDA':
        token = uuid.uuid4().hex
        command = [sys.executable, '-B', cfg['lease_tool'], '--root', cfg['lease_root'],
                   'run', '--gpu', str(gpu), '--token', token, '--owner', 'world_pilot',
                   '--min-free-mib', '16000', '--timeout', '180', '--', *blender]
    else:
        command = blender
    with logpath.open('a') as stream:
        stream.write(f'RENDER {split}/{name} gpu={gpu} device={device}\n')
        stream.flush()
        result = subprocess.run(command, env=env, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode != 0:
        raise RuntimeError(f'Blender/lease failed for {name}; see {logpath}')
    for route, kind in TRACKS:
        frames = dest / route / f'render_{route}_{kind}'
        if any(not (frames / f'{frame:04d}.png').is_file() for frame in range(1, 82)):
            raise RuntimeError(f'Incomplete frames for {name} {route}/{kind}; see {logpath}')
    for kind in ('color', 'white'):
        shutil.copyfile(dest / 'A' / f'render_A_{kind}' / '0001.png',
                        dest / 'B' / f'render_B_{kind}' / '0001.png')
    for route, kind in TRACKS:
        frames = dest / route / f'render_{route}_{kind}'
        target = dest / route / f'{route}_{kind}.mp4'
        pending = dest / route / f'{route}_{kind}.pending.mp4'
        command = [cfg['ffmpeg'], '-y', '-nostdin', '-v', 'error', '-xerror',
                   '-framerate', '16', '-start_number', '1', '-i', str(frames / '%04d.png'),
                   '-frames:v', '81', '-c:v', 'libx264', '-threads', '2', '-g', '1',
                   '-qp', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                   '-progress', 'pipe:1', str(pending)]
        encoded = subprocess.run(command, env=env, capture_output=True, text=True, check=True)
        counts = re.findall(r'(?m)^frame=(\d+)\s*$', encoded.stdout)
        if not counts or int(counts[-1]) != 81:
            raise RuntimeError(f'Encoding did not produce 81 frames: {pending}')
        pending.replace(target)
    (dest / 'DONE.json').write_text(json.dumps({'split': split, 'id': name,
                                               'frames': 81, 'fps': 16,
                                               'color_samples': 96, 'white_samples': 16}, indent=2) + '\n')
    return name, 'rendered'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('check', 'run'))
    parser.add_argument('--config', type=Path, default=HERE / 'config.server.json')
    parser.add_argument('--output-root', type=Path, help='new dedicated directory for rendered samples')
    parser.add_argument('--split', choices=('train', 'eval', 'both'), default='both')
    parser.add_argument('--id', dest='only_id', help='render one frozen sample ID')
    parser.add_argument('--limit', type=int, help='render first N selected samples')
    parser.add_argument('--gpus', default='0,1,2,3,4,5,6,7')
    parser.add_argument('--device', choices=('CUDA', 'CPU'), default='CUDA')
    args = parser.parse_args()
    cfg = read_config(args.config)
    manifest = json.loads(MANIFEST.read_text())
    if manifest['status'] != 'completed' or (len(manifest['train_ids']), len(manifest['eval_ids'])) != (5682, 631):
        raise ValueError('Unexpected split manifest')
    rows = selected(manifest, args.split, args.only_id, args.limit)
    check_inputs(cfg, rows)
    if args.stage == 'check':
        return
    if args.output_root is None:
        parser.error('--output-root is required for run')
    gpus = [int(x.strip()) for x in args.gpus.split(',')]
    if not gpus or len(set(gpus)) != len(gpus) or any(gpu < 0 for gpu in gpus):
        parser.error('--gpus must list distinct nonnegative indices')
    output_root = args.output_root.expanduser().resolve()
    output_guard(cfg, output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    with (output_root / '.static_render.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        env = environment(cfg)
        results = {'rendered': 0, 'skipped': 0, 'failed': 0}
        progress_lock = threading.Lock()
        def lane(gpu, subset):
            for split, name in subset:
                try:
                    _, status = render_one(cfg, split, name, output_root, gpu, env, args.device)
                except Exception as exc:
                    status = 'failed'
                    detail = str(exc)
                with progress_lock:
                    results[status] += 1
                    done = sum(results.values())
                    if status == 'failed':
                        print(f'FAILED {name}: {detail}', file=sys.stderr, flush=True)
                    else:
                        print(f'{status.upper()} {name} {done}/{len(rows)}', flush=True)

        with ThreadPoolExecutor(max_workers=len(gpus)) as pool:
            futures = [pool.submit(lane, gpu, rows[index::len(gpus)])
                       for index, gpu in enumerate(gpus)]
            for future in as_completed(futures):
                future.result()
        print('BATCH_RESULT', json.dumps(results), flush=True)
        if results['failed']:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
