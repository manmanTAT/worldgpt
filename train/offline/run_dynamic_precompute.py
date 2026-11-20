#!/usr/bin/env python3
"""Precompute only the frozen 1,035 dynamic train worlds from their real directory."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCE = Path('/home/nvme02/jm/train_dataset/consistency/dynamic/train')
FROZEN_IDS = HERE / 'dynamic_train_ids.json'
sys.path.insert(0, str(HERE.parent))
import prepare_world as preparation

# The worker processes use spawn and import this module before unpickling
# preparation.worker; set its source in both parent and worker processes.
preparation.SOURCE = SOURCE
preparation.WORLD_FAILURES = HERE.parent / 'reports/dynamic_train_precompute_failed.json'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gpus', default='0,1,2,3,4,5')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    expected = json.loads(FROZEN_IDS.read_text())
    if len(expected) != 1035 or len(set(expected)) != 1035:
        raise ValueError('Unexpected frozen dynamic train list')
    actual = {p.name for p in SOURCE.iterdir() if p.is_dir()}
    if actual != set(expected):
        raise RuntimeError(f'Dynamic train source changed: expected={len(expected)} '
                           f'actual={len(actual)} missing={sorted(set(expected)-actual)[:5]} '
                           f'extra={sorted(actual-set(expected))[:5]}')
    print('DYNAMIC_TRAIN_SOURCE', SOURCE, 'worlds', len(expected), flush=True)
    sys.argv = [str(HERE / 'prepare_world.py'), *expected, '--gpus', args.gpus]
    if args.dry_run:
        sys.argv.append('--dry-run')
    preparation.main()
    if not args.dry_run:
        missing = [name for name in expected if not (HERE.parent / 'encoded' / (name + '.pt')).is_file()]
        if missing:
            raise RuntimeError(f'Dynamic train caches missing: {len(missing)}; first={missing[:5]}')


if __name__ == '__main__':
    main()
