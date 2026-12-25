"""Resumable Cycles rendering and video encoding for an approved dynamic scene."""

import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time

from PIL import Image


B = Path(os.environ['DYNAMIC_WORK_ROOT'])
S = Path(__file__).parent
BL = os.environ['DYNAMIC_BLENDER']
FFMPEG = os.environ['DYNAMIC_FFMPEG']
OCC = os.environ.get('DYNAMIC_GPU_LEASE', '')
OCCR = os.environ.get('DYNAMIC_GPU_LEASE_ROOT', '')
env = os.environ.copy()
stop = threading.Event()
verify = None  # Installed by run_dynamic.py to verify the final videos.


def atomic(path, data):
    temp = path.with_name(path.name + '.' + str(threading.get_ident()) + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    temp.replace(path)


def state(job, stage, **extra):
    path = B / 'state' / (job['id'] + '.json')
    data = json.loads(path.read_text()) if path.exists() else {
        'id': job['id'], 'asset': job['asset'], 'source': job['source'], 'output': job['output']}
    data.update(stage=stage, updated=time.time(), **extra)
    atomic(path, data)


def check_pngs(out, repair=False):
    failures = []
    for tag in 'AB':
        for kind in ('color', 'white'):
            folder = out / tag / f'render_{tag}_{kind}'
            for frame in range(1, 82):
                path = folder / f'{frame:04d}.png'
                if not path.is_file():
                    failures.append(str(path))
                    continue
                try:
                    with Image.open(path) as image:
                        if image.size != (576, 320):
                            raise ValueError(image.size)
                        image.verify()
                except Exception:
                    failures.append(str(path))
                    if repair:
                        path.rename(path.with_name(path.name + '.corrupt.' + str(time.time_ns())))
    return failures


def command(argv, log, job, gpu):
    with log.open('a') as output:
        process = subprocess.Popen(argv, stdout=output, stderr=subprocess.STDOUT,
                                   env=env if OCC else dict(env, CUDA_VISIBLE_DEVICES=str(gpu)))
        while process.poll() is None:
            if stop.is_set() or (B / 'STOP').exists():
                stop.set()
                process.send_signal(signal.SIGTERM)
                process.wait(timeout=120)
                return -15
            frames = sum(1 for file in Path(job['output']).glob('*/render_*/*.png')
                         if file.stem.isdigit())
            state(job, 'rendering', gpu=gpu, png_frames=frames, expected_png_frames=324)
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                pass
        return process.returncode


def encode(job):
    out = Path(job['output'])
    if check_pngs(out):
        raise RuntimeError(f'PNG frames incomplete: {job["id"]}')
    for tag in 'AB':
        for kind in ('color', 'white'):
            video = out / tag / f'{tag}_{kind}.mp4'
            temp = video.with_name(video.stem + '.partial.mp4')
            subprocess.run([FFMPEG, '-v', 'error', '-y', '-framerate', '16',
                            '-start_number', '1', '-i',
                            str(out / tag / f'render_{tag}_{kind}/%04d.png'),
                            '-frames:v', '81', '-c:v', 'libx264', '-threads', '4',
                            '-pix_fmt', 'yuv420p', '-g', '1', '-qp', '18',
                            '-movflags', '+faststart', str(temp)], check=True)
            temp.replace(video)


def render(job, gpu):
    if verify is None:
        raise RuntimeError('Video verification callback is missing')
    out = Path(job['output'])
    motion = json.loads((out / 'motion.json').read_text())
    config = {'input_hash': motion['input_hash'],
              'renderer_sha256': hashlib.sha256((S / 'render_pair.py').read_bytes()).hexdigest(),
              'color_samples': 96, 'white_samples': 16, 'fps': 16,
              'frames': 81, 'resolution': [576, 320]}
    config_path = out / 'render_config.json'
    if config_path.is_file() and json.loads(config_path.read_text()) != config:
        raise RuntimeError(f'Render settings changed; inspect existing frames: {out}')
    atomic(config_path, config)
    check_pngs(out, repair=True)
    for attempt in range(2):
        if stop.is_set() or (B / 'STOP').exists():
            state(job, 'interrupted')
            return False
        blender_cmd = [BL, '-b', str(out / 'geometry/scene.blend'), '-t', '4',
                       '--python-exit-code', '1', '--python', str(S / 'render_pair.py'),
                       '--', str(out), 'CUDA', '96', '16']
        argv = ([sys.executable, '-B', OCC, '--root', OCCR, 'run', '--gpu', str(gpu),
                 '--owner', 'dynamic_expansion_23x50', '--min-free-mib', '16000',
                 '--timeout', '3600', '--'] + blender_cmd) if OCC else blender_cmd
        result = command(argv, B / 'logs' / (job['id'] + '_render.log'), job, gpu)
        if result == 0:
            break
        check_pngs(out, repair=True)
    else:
        raise RuntimeError(f'Blender render failed after two attempts: {job["id"]}')
    state(job, 'encoding')
    encode(job)
    state(job, 'verifying')
    verify(job)
    state(job, 'complete', png_frames=324, videos=4, error=None)
    return True
