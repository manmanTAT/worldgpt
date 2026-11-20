#!/usr/bin/env python3
"""Reproduce the train-only, six-GPU, 10k-step-per-expert lambda=2 run."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / 'data/train_10000_lambda2_config.json'
DEFAULT_ROOT = Path('/home/nvme02/jm/train')


def frozen():
    cfg = json.loads(TEMPLATE.read_text(encoding='utf-8'))
    worlds, clips = cfg['worlds'], cfg['clips']
    assert len(worlds) == 6717 and len(clips) == 13600
    assert all(row['source_split'] == 'train' for row in worlds + clips)
    assert cfg['training']['steps'] == 10000
    assert cfg['training']['region_lambda'] == 2.0
    assert cfg['training']['expected_world_size'] == 3
    assert len(cfg['training']['allowed_text_edit_ids']) == 4600
    return cfg


def source_groups(cfg):
    worlds = {}
    for row in cfg['worlds']:
        worlds.setdefault(str(Path(row['root']).parent), set()).add(row['id'])
    clips = {}
    for row in cfg['clips']:
        clips.setdefault((row['category'], str(Path(row['source']).parent.parent)), set()).add(row['id'])
    if sorted(map(len, worlds.values())) != [1035, 5682]:
        raise ValueError('Unexpected world source groups')
    if sorted(map(len, clips.values())) != [4600, 9000]:
        raise ValueError('Unexpected clip source groups')
    return worlds, clips


def check_sources(cfg):
    worlds, clips = source_groups(cfg)
    for path, expected in worlds.items():
        actual = {p.name for p in Path(path).iterdir() if p.is_dir()}
        if actual != expected:
            raise RuntimeError(f'{path}: expected {len(expected)} worlds, found {len(actual)}; '
                               f'missing={sorted(expected - actual)[:5]}, extra={sorted(actual - expected)[:5]}')
    for (category, path), expected in clips.items():
        actual = {category + '_' + p.stem for p in (Path(path) / 'grain').glob('*.mp4')}
        if actual != expected:
            raise RuntimeError(f'{path}: expected {len(expected)} clips, found {len(actual)}; '
                               f'missing={sorted(expected - actual)[:5]}, extra={sorted(actual - expected)[:5]}')
    print('SOURCE_CHECK_OK worlds=6717 text=4600 finger=9000 train_only=1', flush=True)
    return worlds, clips


def invoke(script, args, env, dry_run=False):
    command = [sys.executable, '-u', str(HERE / script), *args]
    if dry_run:
        command.append('--dry-run')
    print('STAGE', script, 'DRY_RUN' if dry_run else 'RUN', flush=True)
    subprocess.run(command, env=env, check=True)


def precompute(cfg, env, gpus, dry_run):
    worlds, clips = check_sources(cfg)
    for source in worlds:
        stage_env = dict(env, WORLDGPT_WORLD_SOURCE=source,
                         WORLDGPT_WORLD_IS_STATIC='1' if '/static/' in source else '0')
        invoke('offline/prepare_world.py', ['--gpus', gpus], stage_env, dry_run)
    text_source = next(path for (category, path) in clips if category == 'text')
    finger_source = next(path for (category, path) in clips if category == 'finger')
    stage_env = dict(env, WORLDGPT_TEXT_SOURCE=text_source, WORLDGPT_FINGER_SOURCE=finger_source)
    invoke('offline/encode_clips.py', ['--gpus', gpus], stage_env, dry_run)
    invoke('offline/prepare_text_memory.py', ['--gpus', gpus], stage_env, dry_run)
    print('PRECOMPUTE_TRAIN_COMPLETE' if not dry_run else 'PRECOMPUTE_TRAIN_PLAN_COMPLETE', flush=True)


def prepare_run(cfg, root, name):
    if not name or Path(name).name != name or name in ('.', '..'):
        raise ValueError('--run must be a new directory name under train/runs')
    run = root / 'runs' / name
    if run.exists():
        raise FileExistsError(f'Run already exists: {run}; choose a new --run')
    run.mkdir(parents=True)
    cfg['run'] = str(run)
    cfg['index'] = str(run / 'train_index.json')
    cfg['cache_world'] = str(root / 'encoded')
    cfg['cache_clip'] = str(root / 'encoded_clips')
    cfg['training']['mem_dir'] = str(root / 'encoded')
    cfg['training']['slot_dir'] = str(root / 'surface_slots')
    cfg['training']['edit_dir'] = str(root / 'edit_memory_text')
    cfg['dataset_source_config'] = str(TEMPLATE)
    cfg['evaluate_after_training'] = False
    index = {key: cfg[key] for key in ('worlds', 'clips', 'prompt', 'negative_prompt')}
    (run / 'train_index.json').write_text(json.dumps(index, indent=2) + '\n', encoding='utf-8')
    (run / 'config.json').write_text(json.dumps(cfg, indent=2) + '\n', encoding='utf-8')
    print('RUN_CONFIG_READY', run, flush=True)
    return run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('inspect', 'precompute', 'check', 'train'))
    parser.add_argument('--run', help='new run name for check or train')
    parser.add_argument('--gpus', default='0,1,2,3,4,5', help='precompute GPU IDs')
    parser.add_argument('--dry-run', action='store_true', help='plan precompute without writing caches')
    parser.add_argument('--min-free-mib', type=int, default=60000)
    args = parser.parse_args()
    cfg = frozen()
    if args.stage == 'inspect':
        check_sources(cfg)
        return
    root = Path(os.environ.get('WORLDGPT_TRAIN_ROOT', DEFAULT_ROOT)).resolve()
    env = dict(os.environ, WORLDGPT_TRAIN_ROOT=str(root))
    if args.stage == 'precompute':
        precompute(cfg, env, args.gpus, args.dry_run)
        return
    if args.dry_run:
        parser.error('--dry-run applies only to precompute')
    if not args.run:
        parser.error('--run is required for check and train')
    check_sources(cfg)
    run = prepare_run(cfg, root, args.run)
    invoke('trainer.py', ['--stage', 'validate', '--run', str(run)], env)
    if args.stage == 'train':
        invoke('trainer.py', ['--run', str(run), '--world-size', '3',
                              '--min-free-mib', str(args.min_free_mib)], env)


if __name__ == '__main__':
    main()
