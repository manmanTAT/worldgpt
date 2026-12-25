#!/usr/bin/env python3
"""Reproduce the approved 23 x 50 dynamic-world dataset from its frozen plan."""

import argparse
import collections
import concurrent.futures
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / 'data'
SRC = HERE / 'src'
VIDEO_NAMES = ('A/A_color.mp4', 'A/A_white.mp4', 'B/B_color.mp4', 'B/B_white.mp4')


def load_jobs(config, output_root):
    manifest = json.loads((DATA / 'manifest.json').read_text())
    eval_ids = set(json.loads((DATA / 'eval_ids.json').read_text()))
    profiles = json.loads((DATA / 'profiles.json').read_text())
    source_hashes = json.loads((DATA / 'source_hashes.json').read_text())
    rows = manifest['groups']
    ids = [j['id'] for j in rows]
    counts = collections.Counter(j['asset'] for j in rows)
    if len(rows) != 1150 or len(set(ids)) != 1150 or len(counts) != 23 or set(counts.values()) != {50}:
        raise RuntimeError('The frozen manifest is not the approved 23 x 50 plan')
    if len(eval_ids) != 115 or not eval_ids.issubset(ids):
        raise RuntimeError('The frozen eval split is incomplete')
    if set(source_hashes) != set(ids):
        raise RuntimeError('The frozen source checksums are incomplete')
    static_root = Path(config['static_root'])
    asset_root = Path(config['assets_root'])
    sources = {}
    for source in {j['source'] for j in rows}:
        matches = [static_root / split / source for split in ('train', 'eval')
                   if (static_root / split / source / 'geometry/scene.blend').is_file()]
        if len(matches) != 1:
            raise RuntimeError(f'Source scene missing or ambiguous: {source}')
        sources[source] = matches[0]
    missing_assets = [a for a in counts if not (asset_root / a / 'animated.blend').is_file()]
    if missing_assets:
        raise RuntimeError(f'Animated assets missing: {missing_assets}')
    for asset in counts:
        source = asset_root / asset / 'animated.blend'
        if hash_file(source) != profiles[asset]['sha256']:
            raise RuntimeError(f'Approved animated asset changed: {source}')
    jobs = []
    for source in rows:
        job = copy.deepcopy(source)
        job['source_scene'] = str(sources[job['source']])
        job['source_scene_sha256'] = source_hashes[job['id']]
        job['split'] = 'eval' if job['id'] in eval_ids else 'train'
        job['output'] = str(output_root / job['split'] / job['id'])
        jobs.append(job)
    return jobs, profiles


def is_complete(job):
    out = Path(job['output'])
    proof = out / 'verification.json'
    if not proof.is_file() or not (out / 'geometry/scene.blend').is_file():
        return False
    try:
        if json.loads(proof.read_text()).get('passed') is not True:
            return False
    except (ValueError, OSError):
        return False
    return all((out / name).is_file() and (out / name).stat().st_size > 0 for name in VIDEO_NAMES)


def prepare_profiles(profiles, config, work_root, blender, environment, need_lamp):
    asset_root = Path(config['assets_root'])
    runtime = copy.deepcopy(profiles)
    for name, profile in runtime.items():
        profile['asset_file'] = str(asset_root / name / 'animated.blend')
        if 'placement_asset_file' in profile:
            profile['placement_asset_file'] = str(work_root / 'desk_lamp_placement.blend')
    (work_root / 'profiles.json').write_text(json.dumps(runtime))
    placement = work_root / 'desk_lamp_placement.blend'
    if need_lamp and not placement.is_file():
        log = work_root / 'bake_wires.log'
        with log.open('w') as output:
            result = subprocess.run([blender, '-b', '-t', '2', '--python-exit-code', '1',
                                     '--python', str(SRC / 'bake_wires.py')],
                                    stdout=output, stderr=subprocess.STDOUT, env=environment)
        if result.returncode or not placement.is_file():
            raise RuntimeError(f'Desk lamp wire bake failed; see {log}')


def hash_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('check', 'run', 'status'))
    default = ROOT / 'common/build.local.json'
    parser.add_argument('--config', default=str(default if default.exists() else ROOT / 'common/build_config.json'))
    parser.add_argument('--output-root', help='Override the result directory in the config')
    parser.add_argument('--gpus', default='0')
    parser.add_argument('--ids', nargs='+', help='Run only these approved scene IDs')
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    from build import load_config, environment as build_environment
    shared = load_config(Path(args.config))
    if args.action == 'run' and not args.output_root:
        parser.error('--output-root is required when building new dynamic scenes')
    output_root = Path(args.output_root or HERE / 'new_dynamic').resolve()
    work_root = output_root.parent / (output_root.name + '_work')
    config = dict(static_root=str(shared['native_dataset'] / 'consistency/static'),
                  assets_root=str(shared['dynamic_assets']), blender=shared['blender'],
                  ffmpeg=shared['ffmpeg'])
    jobs, profiles = load_jobs(config, output_root)
    if args.ids:
        selected = set(args.ids)
        jobs = [job for job in jobs if job['id'] in selected]
        if len(jobs) != len(selected):
            raise RuntimeError('Some requested scene IDs are absent from the frozen manifest')
    pending_jobs = [job for job in jobs if not is_complete(job)]
    complete = len(jobs) - len(pending_jobs)
    print(json.dumps({'jobs': len(jobs), 'train': sum(j['split'] == 'train' for j in jobs),
                      'eval': sum(j['split'] == 'eval' for j in jobs),
                      'complete': complete, 'pending': len(jobs) - complete,
                      'output_root': str(output_root)}, ensure_ascii=False), flush=True)
    if args.action != 'run' or complete == len(jobs):
        return 0

    blender = config['blender']
    if not Path(blender).is_file() or not os.access(blender, os.X_OK):
        raise RuntimeError(f'Blender executable unavailable: {blender}')
    ffmpeg = config.get('ffmpeg')
    if not ffmpeg or ffmpeg == 'auto':
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    if not Path(ffmpeg).is_file() or not os.access(ffmpeg, os.X_OK):
        raise RuntimeError(f'FFmpeg executable unavailable: {ffmpeg}')
    gpus = [int(value) for value in args.gpus.split(',')]
    if not gpus or len(gpus) != len(set(gpus)):
        raise RuntimeError('Supply at least one unique GPU ID')
    work_root.mkdir(parents=True, exist_ok=True)
    for folder in ('state', 'logs', 'jobs'):
        (work_root / folder).mkdir(exist_ok=True)
    lock = (work_root / 'run.lock').open('a+')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    output_root.joinpath('train').mkdir(parents=True, exist_ok=True)
    output_root.joinpath('eval').mkdir(parents=True, exist_ok=True)

    environment = build_environment(shared)
    environment.update(DYNAMIC_OUTPUT_ROOT=str(output_root), DYNAMIC_WORK_ROOT=str(work_root),
                       DYNAMIC_STATIC_ROOT=str(Path(config['static_root']).resolve()),
                       DYNAMIC_DATA_ROOT=str(DATA), DYNAMIC_BLENDER=blender, DYNAMIC_FFMPEG=ffmpeg)
    if config.get('gpu_lease'):
        environment['DYNAMIC_GPU_LEASE'] = config['gpu_lease']
        environment['DYNAMIC_GPU_LEASE_ROOT'] = config['gpu_lease_root']
    if config.get('ld_library_path'):
        environment['LD_LIBRARY_PATH'] = config['ld_library_path']
    os.environ.update(environment)
    prepare_profiles(profiles, config, work_root, blender, environment,
                     any(job['asset'] == 'desk_lamp_arm_01' for job in pending_jobs))

    sys.path.insert(0, str(SRC))
    import render_all as engine
    engine.env = environment
    engine.B = work_root
    engine.S = SRC
    build_slots = threading.Semaphore(3)

    def build(job):
        out = Path(job['output'])
        motion = out / 'motion.json'
        if motion.is_file() and (out / 'geometry/scene.blend').is_file():
            if json.loads(motion.read_text()).get('build_passed'):
                return
        if out.exists():
            raise RuntimeError(f'Partial scene needs inspection before retry: {out}')
        job_file = work_root / 'jobs' / (job['id'] + '.json')
        job_file.write_text(json.dumps(job))
        log = work_root / 'logs' / (job['id'] + '_build.log')
        with build_slots, log.open('w') as output:
            result = subprocess.run([blender, '-b', '-t', '2', '--python-exit-code', '1',
                                     '--python', str(SRC / 'build_expansion.py'), '--', str(job_file)],
                                    stdout=output, stderr=subprocess.STDOUT, env=environment)
        if result.returncode or not motion.is_file():
            raise RuntimeError(f'Scene build failed: {job["id"]}; see {log}')

    def verify(job):
        out = Path(job['output'])
        if engine.check_pngs(out):
            raise RuntimeError(f'PNG frames missing: {job["id"]}')
        motion = json.loads((out / 'motion.json').read_text())
        if not motion['build_passed'] or hash_file(Path(job['source_scene']) / 'geometry/scene.blend') != motion['source_scene_sha256']:
            raise RuntimeError(f'Source or scene proof mismatch: {job["id"]}')
        import imageio_ffmpeg
        checks = []
        for name in VIDEO_NAMES:
            video = out / name
            decoded = imageio_ffmpeg.read_frames(str(video))
            info = next(decoded)
            frames = sum(1 for _ in decoded)
            if info['size'] != (576, 320) or frames != 81 or abs(info['fps'] - 16) > 0.01:
                raise RuntimeError(f'Video format mismatch: {video}')
            checks.append({'file': str(video), 'sha256': hash_file(video),
                           'width': info['size'][0], 'height': info['size'][1],
                           'fps': info['fps'], 'frames': frames})
        result = {'passed': True, 'job': job['id'], 'videos': checks,
                  'camera_files_recalibrated': True, 'source_unchanged': True,
                  'frames': 81, 'fps': 16, 'resolution': [576, 320], 'verified': time.time()}
        engine.atomic(out / 'verification.json', result)
        return result

    engine.build = build
    engine.verify = verify
    pending = queue.Queue()
    for job in pending_jobs:
        pending.put(job)
    failures = []

    def worker(gpu):
        while True:
            try:
                job = pending.get_nowait()
            except queue.Empty:
                return
            try:
                build(job)
                if not engine.render(job, gpu):
                    raise RuntimeError('Rendering interrupted')
                print('COMPLETE', job['id'], flush=True)
            except Exception as exc:
                failures.append((job['id'], str(exc)))
                print('FAILED', job['id'], str(exc), flush=True)
            finally:
                pending.task_done()

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(gpus)) as pool:
        list(pool.map(worker, gpus))
    print(json.dumps({'complete': sum(map(is_complete, jobs)), 'failed': failures[:20],
                      'failure_count': len(failures)}, ensure_ascii=False), flush=True)
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
