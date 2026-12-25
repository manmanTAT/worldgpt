#!/usr/bin/env python3
"""Five-tip NME (% of GT mask bbox long side), conditional on a matched hand."""
import numpy as np
TIPS = (4, 8, 12, 16, 20)

def score(reference, prediction, scale):
    reference = np.asarray(reference, dtype=np.float64)
    if reference.shape != (21, 2) or not np.isfinite(reference).all() or scale <= 0:
        raise ValueError("Expected finite (21,2) reference and positive scale")
    if prediction is None:
        return {"sum_normalized_error": 0.0, "tips": 0, "nme_percent": None}
    prediction = np.asarray(prediction, dtype=np.float64)
    if prediction.shape != reference.shape or not np.isfinite(prediction).all():
        raise ValueError("Invalid prediction")
    errors = np.linalg.norm(prediction[list(TIPS)] - reference[list(TIPS)], axis=1) / scale
    return {"sum_normalized_error": float(errors.sum()), "tips": 5,
            "nme_percent": 100.0 * float(errors.mean())}

if __name__ == "__main__":
    from finger_common import main
    main(("fingertip_nme",))
