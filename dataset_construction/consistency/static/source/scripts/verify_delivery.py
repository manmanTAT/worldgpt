#!/usr/bin/env python3
"""Read-only technical checks; no visual acceptance and no scene evaluation.

Evaluate the actual .blend cameras separately with pilot_verify_cam.py.
All paths printed by this tool are pair-relative, without deployment identity.
"""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import sys

W, H, N, FPS = 576, 320, 81, 16
K = [[304., 0., 288.], [0., 304., 160.], [0., 0., 1.]]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def command(argv):
    result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    # Errors may contain deployment paths: print a generic reason, not stderr.
    require(result.returncode == 0, f'{Path(argv[0]).name} failed (exit {result.returncode})')
    return result.stdout


def matrix(value, rows, cols):
    require(isinstance(value, list) and len(value) == rows, 'matrix row count')
    require(all(isinstance(r, list) and len(r) == cols for r in value), 'matrix column count')
    require(all(isinstance(x, (int, float)) and math.isfinite(x) for r in value for x in r),
            'nonfinite/invalid matrix')


def cameras(pair):
    docs = {}
    for tag in 'AB':
        doc = json.loads((pair / tag / f'camera_{tag}.json').read_text())
        require([doc['width'], doc['height'], doc['fps']] == [W, H, FPS], 'camera dimensions/fps')
        require(len(doc['frames']) == N, 'camera frame count')
        for i, frame in enumerate(doc['frames']):
            require(frame['frame'] == i + 1, 'camera frame index')
            require(abs(frame['timestamp_seconds'] - i / FPS) < 1e-8, 'camera timestamp')
            matrix(frame['K'], 3, 3)
            require(max(abs(frame['K'][r][c] - K[r][c]) for r in range(3) for c in range(3)) < 1e-6,
                    'camera intrinsics')
            matrix(frame['camera_to_world_blender'], 4, 4)
        docs[tag] = doc
    a = docs['A']['frames'][0]['camera_to_world_blender']
    b = docs['B']['frames'][0]['camera_to_world_blender']
    require(max(abs(a[r][c] - b[r][c]) for r in range(4) for c in range(4)) < 1e-6,
            'A/B first camera pose differs')


def check(pair, ffmpeg, ffprobe, require_pngs=False):
    for name in ('geometry/scene.blend', 'geometry/cameras.npz', 'anchor_revisit.json'):
        require((pair / name).is_file() and (pair / name).stat().st_size > 0, f'missing {name}')
    cameras(pair)
    tracks = []
    for tag in 'AB':
        for kind in ('color', 'white'):
            relative = f'{tag}/{tag}_{kind}.mp4'
            video = pair / relative
            require(video.is_file(), f'missing {relative}')
            info = json.loads(command([
                ffprobe, '-v', 'error', '-select_streams', 'v:0', '-count_frames',
                '-show_streams', '-of', 'json', str(video)]))
            require(len(info.get('streams', [])) == 1, f'{relative}: no video stream')
            stream = info['streams'][0]
            require([stream['width'], stream['height']] == [W, H], f'{relative}: size')
            require(stream['codec_name'] == 'h264' and stream['pix_fmt'] == 'yuv420p',
                    f'{relative}: encoding')
            require(Fraction(stream['avg_frame_rate']) == FPS, f'{relative}: fps')
            require(int(stream.get('nb_read_frames', -1)) == N, f'{relative}: decoded frame count')
            progress = command([
                ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-err_detect', 'explode',
                '-i', str(video), '-map', '0:v:0', '-progress', 'pipe:1', '-f', 'null', '-'])
            counts = re.findall(rb'(?m)^frame=\s*(\d+)\s*$', progress)
            require(bool(counts) and int(counts[-1]) == N, f'{relative}: full decode incomplete')
            if require_pngs:
                folder = pair / tag / f'render_{tag}_{kind}'
                expected = {f'{f:04d}.png' for f in range(1, N + 1)}
                require({p.name for p in folder.glob('*.png')} == expected, f'{relative}: PNG sequence')
                for f in sorted(expected):
                    header = (folder / f).read_bytes()[:24]
                    require(header[:8] == b'\x89PNG\r\n\x1a\n' and len(header) == 24,
                            f'{relative}: invalid PNG header')
                    require(struct.unpack('>II', header[16:24]) == (W, H), f'{relative}: PNG size')
            tracks.append({'track': relative, 'decoded_frames': N, 'fps': FPS, 'size': [W, H]})
    return {'technical_pass': True, 'tracks': tracks, 'camera_json_frames_per_route': N,
            'visual_approval': False, 'blend_camera_evaluation': 'run pilot_verify_cam.py separately'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pair', type=Path)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--ffprobe', default='ffprobe')
    parser.add_argument('--require-pngs', action='store_true')
    args = parser.parse_args()
    try:
        report = check(args.pair, args.ffmpeg, args.ffprobe, args.require_pngs)
    except (ValueError, KeyError, TypeError, OSError, IndexError) as error:
        # Do not include paths from OSError messages in a shareable report.
        reason = type(error).__name__ if isinstance(error, OSError) else str(error)
        print(json.dumps({'technical_pass': False, 'reason': reason}, ensure_ascii=False))
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
