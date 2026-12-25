#!/usr/bin/env python3
"""21-joint PCK; missing predicted hands count as 21 incorrect joints."""
import numpy as np

def score(reference, prediction, scale, threshold=0.05):
    reference = np.asarray(reference, dtype=np.float64)
    if reference.shape != (21, 2) or not np.isfinite(reference).all() or scale <= 0:
        raise ValueError("Expected finite (21,2) reference and positive scale")
    if prediction is None:
        return {"correct": 0, "total": 21, "pck_percent": 0.0}
    prediction = np.asarray(prediction, dtype=np.float64)
    if prediction.shape != reference.shape or not np.isfinite(prediction).all():
        raise ValueError("Invalid prediction")
    distances = np.linalg.norm(prediction - reference, axis=1) / scale
    correct = int(np.count_nonzero(distances <= threshold))
    return {"correct": correct, "total": 21, "pck_percent": 100.0 * correct / 21}

if __name__ == "__main__":
    from finger_common import main
    main(("pck",))
