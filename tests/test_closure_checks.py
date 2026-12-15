import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"visual_improvements"))
sys.path.insert(0, str(ROOT/"tests"))
from validation_checks import check_coordinates, check_loop, check_summary, check_viewport, check_video_stream
from pass1_fingerprint import fingerprint, inventory, reusable, digest_file


class ValidationControls(unittest.TestCase):
    def setUp(self):
        self.q = np.arange(18, dtype=float).reshape(3, 2, 3)
        self.ids = ["A:1:CA", "A:2:CA"]

    def test_endpoint_sum(self):
        bad = self.q.copy()
        bad[-1] += self.q[-2]
        with self.assertRaisesRegex(ValueError, "Coordinate error"):
            check_coordinates(bad, self.q, self.ids, self.ids)

    def test_nan_count_and_permutation(self):
        bad = self.q.copy()
        bad[1, 0, 0] = np.nan
        for q, ids in [(bad,self.ids), (self.q[:,:1],self.ids[:1]),
                       (self.q,self.ids[::-1])]:
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                check_coordinates(q, self.q, ids, self.ids)

    def test_empty_molecular_viewport(self):
        viewport = np.zeros((100, 100, 3), dtype=np.uint8)
        with self.assertRaisesRegex(ValueError, "empty"):
            check_viewport(viewport)
        viewport[30:70,30:70] = 120
        self.assertGreater(check_viewport(viewport)["foreground_fraction"], .1)

    def test_abrupt_loop(self):
        with self.assertRaisesRegex(ValueError, "seam"):
            check_loop(self.q, 20, .1)
        check_loop(np.zeros_like(self.q), 1, .1)

    def test_video_metadata(self):
        stream = {"nb_frames":"47", "width":1280, "height":720, "avg_frame_rate":"24/1"}
        check_video_stream(stream, 47, (1280,720), 24)
        for key, value in (("nb_frames","46"),("width",640),("avg_frame_rate","25/1")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_video_stream(dict(stream, **{key:value}), 47, (1280,720), 24)

    def test_false_summary(self):
        with self.assertRaisesRegex(ValueError, "summary"):
            check_summary(.54, .01)


class EvidenceControls(unittest.TestCase):
    def test_resume_rejects_changed_inputs_outputs_and_logs(self):
        with tempfile.TemporaryDirectory(prefix="pass one ") as temp:
            root = Path(temp)
            source, output, log = (root/n for n in ("fixture.dat","result.dat","run.log"))
            for f in (source, output, log):
                f.write_text("original")
            def fp():
                return fingerprint([sys.executable,"-V"],root,{},inventory([source]),[output])
            current = fp()
            prior = {"status":"passed","fingerprint":current,"log":str(log),
                     "log_sha256":digest_file(log),"expected_outputs":[str(output)],
                     "output_hashes":inventory([output])}
            self.assertTrue(reusable(prior, current)[0])
            source.write_text("changed source")
            self.assertFalse(reusable(prior, fp())[0])
            source.write_text("original")
            output.write_text("corrupted")
            self.assertFalse(reusable(prior, fp())[0])
            output.write_text("original")
            log.write_text("changed log")
            self.assertFalse(reusable(prior, fp())[0])
            log.unlink()
            self.assertFalse(reusable(prior, fp())[0])


if __name__ == "__main__":
    unittest.main()
