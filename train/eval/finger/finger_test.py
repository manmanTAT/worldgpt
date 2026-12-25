#!/usr/bin/env python3
"""Numerical and missing-data tests for the evaluation contract."""
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.signal import convolve2d

from finger_pck import score as pck
from finger_fingertip_nme import score as nme
from finger_ssim import score as ssim
from finger_common import (reference_hands, match_predictions, parse_ids,
                           summarize_clip, summarize_all, load_frames)

class FingerTests(unittest.TestCase):
    def setUp(self):
        self.points = np.column_stack((np.arange(21), np.arange(21))).astype(float)

    def test_identical_and_uniform_shift(self):
        self.assertEqual(pck(self.points, self.points, 100)["pck_percent"], 100)
        self.assertEqual(nme(self.points, self.points, 100)["nme_percent"], 0)
        shifted = self.points + [10, 0]
        self.assertEqual(pck(self.points, shifted, 100)["correct"], 0)
        self.assertAlmostEqual(nme(self.points, shifted, 100)["nme_percent"], 10)

    def test_threshold_boundary_and_fingertips(self):
        shifted = self.points + [5, 0]
        self.assertEqual(pck(self.points, shifted, 100)["correct"], 21)
        shifted = self.points.copy()
        shifted[[4, 8, 12, 16, 20], 0] += 10
        self.assertEqual(pck(self.points, shifted, 100)["correct"], 16)
        self.assertAlmostEqual(nme(self.points, shifted, 100)["nme_percent"], 10)

    def test_missing_prediction(self):
        self.assertEqual(pck(self.points, None, 100)["correct"], 0)
        self.assertIsNone(nme(self.points, None, 100)["nme_percent"])
        self.assertEqual(nme(self.points, None, 100)["tips"], 0)

    def test_one_to_one_matching_ignores_detection_order(self):
        left = {"points": self.points.tolist(), "bbox": [0, 0, 21, 21]}
        right = {"points": (self.points + [200, 0]).tolist(), "bbox": [200, 0, 221, 21]}
        hands = [dict(left, scale=21), dict(right, scale=21)]
        self.assertEqual(match_predictions(hands, [right, left]), {0: 1, 1: 0})
        self.assertEqual(match_predictions(hands, [right]), {0: None, 1: 0})

    def test_other_hand_is_not_a_match_when_gt_detector_misses_it(self):
        hands = [{"points": self.points.tolist(), "bbox": [0, 0, 21, 21], "scale": 21},
                 {"points": None, "bbox": [200, 0, 221, 21], "scale": 21}]
        right = {"points": (self.points + [200, 0]).tolist(), "bbox": [200, 0, 221, 21]}
        self.assertEqual(match_predictions(hands, [right]), {0: None})

    def test_gt_mask_matching_and_detection_failure(self):
        mask = np.zeros((100, 100), bool)
        mask[10:50, 10:40] = True
        candidate = {"points": self.points.tolist(), "bbox": [10, 10, 40, 50]}
        hands = reference_hands([candidate], {"left": mask}, .1)
        self.assertEqual(hands[0]["scale"], 40)
        self.assertEqual(hands[0]["gt_detection_index"], 0)
        self.assertIsNone(reference_hands([], {"left": mask}, .1)[0]["points"])

    def test_nme_common_subset_and_pck_missing_penalty(self):
        hands = []
        for method_b in (self.points, None):
            predictions = {}
            for name, pred in (("a", self.points), ("b", method_b)):
                predictions[name] = {"points": pred,
                    "pck": pck(self.points, pred, 100),
                    "fingertip_nme": nme(self.points, pred, 100)}
            hands.append({"points": self.points, "predictions": predictions})
        result = summarize_clip([{"hands": hands}], ["a", "b"], ["pck", "fingertip_nme"])
        self.assertEqual(result["b"]["pck_percent"], 50)
        self.assertEqual(result["b"]["pred_match_percent"], 50)
        self.assertEqual(result["a"]["common_matched_hands"], 1)
        self.assertEqual(result["b"]["common_matched_hands"], 1)
        self.assertEqual(result["b"]["fingertip_nme_percent"], 0)
        missing = summarize_clip([{"hands": hands[1:]}], ["a", "b"], ["pck", "fingertip_nme"])
        self.assertIsNone(missing["a"]["fingertip_nme_percent"])
        combined = summarize_all([{"summary": result}, {"summary": missing}], ["a", "b"], ["pck", "fingertip_nme"])
        self.assertEqual(combined["b"]["pck_percent"], 25)
        self.assertEqual(combined["a"]["fingertip_nme_percent_valid_clips"], 1)

    def test_ssim_identical_empty_mask_and_background(self):
        rng = np.random.default_rng(42)
        im = rng.integers(0, 256, (80, 100, 3), dtype=np.uint8)
        mask = np.zeros(im.shape[:2], bool)
        mask[30:50, 40:60] = True
        self.assertAlmostEqual(ssim(im, im, mask)["ssim"], 1, places=12)
        altered = im.copy()
        altered[:10] = 0
        self.assertAlmostEqual(ssim(im, altered, mask)["ssim"], 1, places=12)
        self.assertIsNone(ssim(im, im, np.zeros_like(mask))["ssim"])

    def test_ssim_against_independent_2d_convolution(self):
        rng = np.random.default_rng(47)
        a = rng.integers(0, 256, (50, 60, 3), dtype=np.uint8)
        b = rng.integers(0, 256, a.shape, dtype=np.uint8)
        axis = np.arange(-5, 6, dtype=float)
        g = np.exp(-axis**2/(2*1.5**2))
        g /= g.sum()
        kernel = np.outer(g, g)
        channels = []
        for channel in range(3):
            x, y = a[..., channel].astype(float), b[..., channel].astype(float)
            conv = lambda z: convolve2d(z, kernel, mode="valid")
            ux, uy = conv(x), conv(y)
            vx, vy = conv(x*x)-ux*ux, conv(y*y)-uy*uy
            cov = conv(x*y)-ux*uy
            c1, c2 = (.01*255)**2, (.03*255)**2
            channels.append(((2*ux*uy+c1)*(2*cov+c2))/((ux*ux+uy*uy+c1)*(vx+vy+c2)))
        expected = np.mean(channels)
        actual = ssim(a, b, np.ones(a.shape[:2], bool))["ssim"]
        self.assertAlmostEqual(actual, expected, places=12)

    def test_frame_folder_validation_and_indexing(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            for i in range(3):
                Image.fromarray(np.full((12, 16, 3), i, np.uint8)).save(folder / f"{i:06d}.png")
            frames, meta = load_frames(folder, [1, 2], 3, 16, "{frame:06d}.png")
            self.assertEqual(int(frames[2][0, 0, 0]), 2)
            self.assertEqual(meta["frame_count"], 3)
            Image.fromarray(np.zeros((12, 16, 3), np.uint8)).save(folder / "000003.png")
            with self.assertRaises(ValueError):
                load_frames(folder, [1, 2], 3, 16, "{frame:06d}.png")
            (folder / "000003.png").unlink()
            (folder / "000000.png").unlink()
            with self.assertRaises(FileNotFoundError):
                load_frames(folder, [1, 2], 3, 16, "{frame:06d}.png")

    def test_ids(self):
        self.assertEqual(parse_ids("0918:0920,1000"), ["0918", "0919", "0920", "1000"])
        with self.assertRaises(ValueError):
            parse_ids("0918,0918")

if __name__ == "__main__":
    unittest.main()
