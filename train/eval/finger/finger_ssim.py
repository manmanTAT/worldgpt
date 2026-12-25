#!/usr/bin/env python3
"""RGB Gaussian SSIM map averaged over GT hand-mask centers, excluding image borders."""
import numpy as np
from scipy.ndimage import gaussian_filter

def score(reference, prediction, mask):
    a, b = np.asarray(reference), np.asarray(prediction)
    if a.shape != b.shape or a.ndim != 3 or a.shape[2] != 3:
        raise ValueError("SSIM expects same-size HWC RGB images")
    if a.dtype != np.uint8 or b.dtype != np.uint8:
        raise ValueError("SSIM expects uint8 RGB (data_range=255)")
    m = np.asarray(mask, dtype=bool).copy()
    if m.shape != a.shape[:2] or min(m.shape) < 11:
        raise ValueError("Invalid mask/image shape")
    # Match the valid 11x11 window region used for scalar Gaussian SSIM.
    m[:5] = False
    m[-5:] = False
    m[:, :5] = False
    m[:, -5:] = False
    count = int(m.sum())
    if not count:
        return {"ssim": None, "pixels": 0}
    a, b = a.astype(np.float64), b.astype(np.float64)
    def filt(x):
        return gaussian_filter(x, sigma=(1.5, 1.5, 0), truncate=3.5, mode="reflect")
    ua, ub = filt(a), filt(b)
    va, vb = filt(a*a) - ua*ua, filt(b*b) - ub*ub
    cov = filt(a*b) - ua*ub
    c1, c2 = (0.01*255)**2, (0.03*255)**2
    s = ((2*ua*ub+c1)*(2*cov+c2)) / ((ua*ua+ub*ub+c1)*(va+vb+c2))
    # Population covariance; no channel mixing; background is not zero-filled.
    return {"ssim": float(s.mean(axis=2)[m].mean()), "pixels": count}

if __name__ == "__main__":
    from finger_common import main
    main(("ssim",))
