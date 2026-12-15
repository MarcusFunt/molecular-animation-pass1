import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "visual_improvements"))
from coordinate_sampling import resample_coordinates, displacement_metrics


class CoordinateSamplingTests(unittest.TestCase):
    def setUp(self):
        self.q = np.arange(30, dtype=float).reshape(5, 2, 3) / 7 + 4

    def test_endpoints_and_knots(self):
        out = resample_coordinates(self.q, 9)
        np.testing.assert_allclose(out[::2], self.q, rtol=0, atol=1e-12)

    def test_midpoint(self):
        out = resample_coordinates(self.q[:2], 3)
        np.testing.assert_allclose(out[1], (self.q[0] + self.q[1]) / 2, rtol=0, atol=1e-12)

    def test_translation_equivariance(self):
        shift = np.array([14.0, -3.2, 0.9])
        np.testing.assert_allclose(resample_coordinates(self.q + shift, 47),
                                   resample_coordinates(self.q, 47) + shift, rtol=0, atol=1e-12)

    def test_old_endpoint_sum_is_detected(self):
        broken = resample_coordinates(self.q, 47)
        broken[-1] = self.q[-2] + self.q[-1]
        self.assertFalse(np.allclose(broken[-1], self.q[-1]))
        self.assertGreater(displacement_metrics(broken)["max_step_A"],
                           displacement_metrics(resample_coordinates(self.q, 47))["max_step_A"])

    def test_invalid_inputs(self):
        for q, n in [(self.q[:0], 47), (self.q[:1], 47), (self.q, 1),
                     (np.full((2, 3, 3), np.nan), 47), (self.q, 2.5)]:
            with self.subTest(shape=q.shape, count=n):
                with self.assertRaises(ValueError):
                    resample_coordinates(q, n)

    def test_step_metrics(self):
        q = np.zeros((3, 1, 3))
        q[1, 0, 0] = 1
        q[2, 0, 0] = 4
        m = displacement_metrics(q)
        self.assertEqual(m["max_step_A"], 3)
        self.assertEqual(m["max_step_from_frame_1_based"], 2)


if __name__ == "__main__":
    unittest.main()
