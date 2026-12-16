import importlib.util
import math
import unittest

from bioadk.trajectory_display import _construct, _internal, interpolate_backbone, resample_display


@unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy is required for display interpolation")
class DisplayTrajectoryTests(unittest.TestCase):
    def test_interpolation_preserves_geometry_and_wraps_torsions(self):
        import numpy as np

        lengths = [3.8, 3.8, 3.8, 3.8]
        angles = [1.9, 1.9, 1.9]
        first = _construct(lengths, angles, [math.radians(179), 0.7], np)
        last = _construct(lengths, angles, [math.radians(-179), 0.7], np)
        middle = np.asarray(interpolate_backbone(first, last, 0.5))
        measured_lengths, _, torsions = _internal(middle.copy(), np)
        np.testing.assert_allclose(measured_lengths, lengths, atol=1e-8)
        self.assertAlmostEqual(abs(torsions[0]), math.pi, places=6)
        np.testing.assert_allclose(interpolate_backbone(first, last, 0), first)
        np.testing.assert_allclose(interpolate_backbone(first, last, 1), last)

    def test_display_retains_source_samples_and_labels_insertions(self):
        import numpy as np

        first = _construct([3.8] * 4, [1.9] * 3, [0.6, 0.8], np).tolist()
        second = [[x + 2, y, z] for x, y, z in first]
        third = [[x + 4, y, z] for x, y, z in first]
        source = {"source_frame_indices": [10, 20, 30], "physical_times_ps": [0, 100, 200],
                  "coordinates": [first, second, third]}
        display, report = resample_display(source, first_source_frame=10, last_source_frame=30)
        self.assertEqual(display["source_frame_indices"], [10, None, 20, None, 30])
        self.assertEqual(display["physical_times_ps"], [0, 50, 100, 150, 200])
        self.assertEqual(display["coordinates"][::2], source["coordinates"])
        self.assertEqual(display["display_frame_mapping"][1]["kind"], "modeled_display_interpolation")
        self.assertFalse(report["display_continuity_warnings"])
        self.assertTrue(report["nonlocal_screen_passed"])
        _, strict = resample_display(source, first_source_frame=10, last_source_frame=30,
                                    displacement_threshold=0.1)
        self.assertTrue(strict["display_continuity_warnings"])

    def test_rejects_mismatched_and_nonfinite_endpoints(self):
        with self.assertRaises(ValueError):
            interpolate_backbone([[0, 0, 0]] * 4, [[0, 0, 0]] * 3, 0.5)
        with self.assertRaises(ValueError):
            interpolate_backbone([[0, 0, 0]] * 4, [[float("nan"), 0, 0]] * 4, 0.5)
        for degenerate in ([[0, 0, 0]] * 4, [[i, 0, 0] for i in range(4)]):
            with self.subTest(degenerate=degenerate), self.assertRaises(ValueError):
                interpolate_backbone(degenerate, degenerate, 0.5)


if __name__ == "__main__":
    unittest.main()
