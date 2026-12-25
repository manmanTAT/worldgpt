#!/usr/bin/env python3
"""Render either consistency subset from frozen native scenes and A/B cameras."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

HERE = Path(__file__).resolve().parent
RENDERERS = {'static': HERE / 'static/source/scripts/pilot_render.py',
             'dynamic': HERE / 'dynamic/src/render_pair.py'}
SOURCE_FILES = ('geometry/scene.blend', 'geometry/cameras.npz', 'A/camera_A.json',
                'B/camera_B.json', 'anchor_revisit.json')
TRACKS = tuple((route, kind) for route in 'AB' for kind in ('color', 'white'))


def check_inputs(cfg, rows):
    root = Path(cfg['source_root'])
    for key in ('assets_root', 'blender', 'ffmpeg'):
        if not Path(cfg[key]).exists():
            raise FileNotFoundError(f'{key}: {cfg[key]}')
    renderer = RENDERERS[cfg['subset']]
    if not renderer.is_file():
        raise FileNotFoundError(renderer)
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


def render_one(cfg, split, name, output_root, gpu, env, device):
    dest = stage_source(cfg, split, name, output_root)
    if complete(dest):
        return name, 'skipped'
    logdir = output_root / 'logs'
    logdir.mkdir(exist_ok=True)
    logpath = logdir / f'{split}_{name}.log'
    blender = [cfg['blender'], '--disable-autoexec', '-b', str(dest / 'geometry/scene.blend'), '-t', '8',
               '--python-exit-code', '1', '--python', str(RENDERERS[cfg['subset']]), '--',
               str(dest), device, '96', '16']
    env = env.copy()
    if device == 'CUDA' and not cfg.get('lease_tool'):
        env['CUDA_VISIBLE_DEVICES'] = str(gpu)
    if device == 'CUDA' and cfg.get('lease_tool'):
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
    if cfg['subset'] == 'static':
        for kind in ('color', 'white'):
            shutil.copyfile(dest / 'A' / f'render_A_{kind}' / '0001.png',
                            dest / 'B' / f'render_B_{kind}' / '0001.png')
    for route, kind in TRACKS:
        frames = dest / route / f'render_{route}_{kind}'
        target = dest / route / f'{route}_{kind}.mp4'
        pending = dest / route / f'{route}_{kind}.pending.mp4'
        command = [cfg['ffmpeg'], '-y', '-nostdin', '-v', 'error', '-xerror',
                   '-framerate', '16', '-start_number', '1', '-i', str(frames / '%04d.png'),
                   '-frames:v', '81', '-c:v', 'libx264', '-threads',
                   '2' if cfg['subset'] == 'static' else '4', '-g', '1',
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
