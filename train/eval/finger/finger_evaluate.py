#!/usr/bin/env python3
"""Run all three finger metrics with one shared landmark extraction/cache."""
from finger_common import main

if __name__ == "__main__":
    main(("pck", "fingertip_nme", "ssim"))
