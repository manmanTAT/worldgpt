#!/usr/bin/env python3
"""Command-line entry point for sampling, metrics and comparison reports."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

from eval_plan import (
    BENCH_JSON, DEFAULT_RUN, HERE, MAPS, PYTHON, SLOTS, TEXT_PYTHON, WORLD_ROOT,
    complete, jobs_for, make_config, outputs_for, prepare_jobs, write_json,
)

if __name__ == '__main__' and Path(sys.prefix).resolve() != PYTHON.parent.parent.resolve():
    os.execv(str(PYTHON), [str(PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]])

from sampling import sample


def check(cfg):
    problems = []
    for model in cfg['models']:
        for job in jobs_for(cfg):
            for output in outputs_for(cfg, model, job):
                if not complete(output, cfg, model):
                    problems.append(str(output))
    if problems:
        raise RuntimeError('Missing/incomplete results: ' + json.dumps(problems[:12]))
    print('EVALUATION_CHECK_PASSED', len(cfg['worlds']), 'worlds', len(cfg['clips']), 'clips', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--protocol',choices=['video','geometry'],default='video',
                        help='video uses aligned MP4 pairs. geometry requires the original benchmark maps and optional OCR environment')
    parser.add_argument('--model', choices=['original', 'trained', 'both'], default='both')
    parser.add_argument('--mode', choices=['self', 'cross', 'both'], default='self')
    parser.add_argument('--stage', choices=['all', 'sample', 'metrics', 'compare', 'check', 'plan'], default='plan')
    parser.add_argument('--run', default=str(DEFAULT_RUN))
    parser.add_argument('--step', type=int, default=10000)
    parser.add_argument('--output', help='default: RUN/evaluation')
    parser.add_argument('--gpus', default='0')
    parser.add_argument('--datasets', default='world,text,finger')
    parser.add_argument('--extra', default='', help='optional self-memory experiments: sms,k41')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--sampling-steps', type=int, default=20)
    parser.add_argument('--cfg-scale', type=float, default=5.)
    parser.add_argument('--text-root', type=Path, help='override text clip directory for this invocation')
    parser.add_argument('--clips', help='comma-separated clip IDs from the selected benchmark subset')
    parser.add_argument('--worlds', help='comma-separated IDs; requires a separate --output')
    parser.add_argument('--world-root', default=str(WORLD_ROOT))
    parser.add_argument('--bench', default=str(BENCH_JSON))
    parser.add_argument('--maps', default=str(MAPS))
    parser.add_argument('--slots', default=str(SLOTS))
    args = parser.parse_args()
    if args.step < 1 or args.sampling_steps < 1:
        parser.error('Step counts must be positive')
    if any(x not in ('world', 'text', 'finger') for x in args.datasets.split(',')):
        parser.error('--datasets accepts world,text,finger')
    cfg = make_config(args)
    if args.stage == 'plan':
        print(json.dumps(dict(run=cfg['run'], output=cfg['output'], mode=cfg['mode'], extras=cfg['extras'],
            plans=[prepare_jobs(cfg, model)[1] for model in cfg['models']]), indent=2))
        return
    if args.stage=='compare' and args.protocol!='geometry':
        parser.error('compare expects geometry reports. Use --protocol geometry')
    if args.stage in ('sample','all') and (cfg['mode']!='self' or cfg['extras']) and 'trained' in cfg['models']:
        missing=[w for w in cfg['worlds'] if not (Path(cfg['maps'])/(w+'.npz')).is_file()]
        if missing:
            parser.error(f'Export maps for {len(missing)} eval worlds first: {missing[:3]}')
    if args.stage in ('metrics','all') and args.protocol=='geometry':
        for world,path in cfg['world_paths'].items():
            for rel in ['geoflow_B.npz','correspondence/B_to_B.npz','correspondence/A_to_B.npz','correspondence/B_to_B_unseen_in_ref.npy']:
                if not (Path(path)/rel).is_file():
                    parser.error(f'Legacy geometry protocol requires {world}/{rel}. Use --protocol video for released videos.')
    if args.stage == 'check':
        check(cfg)
        return
    output = Path(cfg['output'])
    output.mkdir(parents=True, exist_ok=True)
    (output / 'logs').mkdir(exist_ok=True)
    with (output / '.evaluation.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        def terminate(*_):
            raise KeyboardInterrupt('Evaluation terminated')
        signal.signal(signal.SIGTERM, terminate)
        index = output / 'evaluation_index.json'
        if index.is_file() and json.loads(index.read_text())!=cfg:
            parser.error('Incompatible evaluation output exists. Choose a new --output.')
        write_json(index, cfg)
        write_json(output / 'clips/subset.json', cfg['clips'])
        if args.stage in ('all', 'sample'):
            sample(cfg)
            check(cfg)
        if args.stage in ('all', 'metrics'):
            check(cfg)
            if args.protocol=='video':
                from video_metrics import evaluate
                evaluate(cfg)
                return
            subprocess.run([str(TEXT_PYTHON), '-u', str(HERE / 'metrics.py'), '--index', str(index)], check=True)
        if args.stage in ('all', 'compare'):
            subprocess.run([str(PYTHON), '-u', str(HERE / 'build_comparisons.py'), '--index', str(index)], check=True)
    print('EVALUATION_COMPLETE', output, flush=True)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit(130)
