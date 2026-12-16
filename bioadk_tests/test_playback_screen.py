import unittest

from bioadk.playback_screen import analyze


class PlaybackScreenTests(unittest.TestCase):
    def test_detects_static_spans_and_cuts(self):
        data = bytes([0]*4)*14 + bytes([255]*4)*2
        result = analyze(data,width=2,height=2)
        self.assertEqual(result["frame_count"],16)
        self.assertEqual(result["near_static_spans"],[{"first_frame":1,"last_frame":14,"transitions":13}])
        self.assertEqual(result["abrupt_transitions"][0]["from_frame"],14)
        self.assertEqual(result["max_change_8bit"],255)
        self.assertEqual(result["max_change_from_first_8bit"],255)
        self.assertEqual(result["peak_reference_frame"],15)
        self.assertEqual(result["peak_reference_tile_change_8bit"],255)

    def test_rejects_incomplete_frames(self):
        with self.assertRaises(ValueError):
            analyze(b"12345",width=2,height=2)


if __name__ == "__main__":
    unittest.main()
