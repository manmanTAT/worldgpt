#!/usr/bin/env python3
"""Metrics the finger dataset."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dataset_entry import run

if __name__ == '__main__':
    if any(arg == '--prediction' or arg.startswith('--prediction=') for arg in sys.argv[1:]):
        from finger.finger_common import main
        main(('pck', 'fingertip_nme', 'ssim'))
    else:
        run('finger', 'metrics')
