"""Regression tests for real input discovery and render evidence reuse."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pass1_fingerprint import digest_file, fingerprint, inventory, reusable
from pass1_render_evidence import (check_fresh_frames, collect_inputs, expected_frames,
                                   frame_state, render_frames)


class EvidenceRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="pass1 evidence ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.log = self.root / "prior.log"
        self.log.write_text("previous pass", encoding="utf-8")

    def prior(self, fp, outputs):
        return {"status": "passed", "fingerprint": fp, "log": str(self.log),
                "log_sha256": digest_file(self.log),
                "expected_outputs": list(map(str, outputs)), "output_hashes": inventory(outputs)}

    def make_fingerprint(self, inputs, outputs=()):
        return fingerprint([sys.executable, "-V"], self.root, {}, inputs, outputs)

    def test_changed_saved_scene_invalidates_downstream_pass(self):
        scene = self.root / "tests" / "proteinblender_domain.blend"
        scene.parent.mkdir()
        scene.write_bytes(b"first scene")
        outputs = [self.root / "render.blend"]
        outputs[0].write_bytes(b"previous output")
        def inputs():
            record, complete = collect_inputs(self.root, "proteinblender_domain_render", self.root)
            self.assertTrue(complete)
            return record
        prior = self.prior(self.make_fingerprint(inputs(), outputs), outputs)
        self.assertTrue(reusable(prior, self.make_fingerprint(inputs(), outputs))[0])
        scene.write_bytes(b"changed scene")
        self.assertFalse(reusable(prior, self.make_fingerprint(inputs(), outputs))[0])

    @unittest.skipUnless(shutil.which("git"), "Git is required for repository checks")
    def test_dirty_external_script_invalidates_doctor_pass(self):
        repo = self.root / "repositories" / "Molecular_Animation"
        repo.mkdir(parents=True)
        def git(*args):
            subprocess.run(["git", "-C", str(repo), *args], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        git("init")
        pipeline = repo / "pipeline.py"
        pipeline.write_text("print('doctor v1')", encoding="utf-8")
        git("add", "pipeline.py")
        git("-c", "user.name=Pass 1 Test", "-c", "user.email=pass1@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-m", "fixture")
        def inputs():
            record, complete = collect_inputs(self.root, "amadeus_doctor", repo)
            self.assertTrue(complete)
            return record
        prior = self.prior(self.make_fingerprint(inputs()), [])
        self.assertTrue(reusable(prior, self.make_fingerprint(inputs()))[0])
        pipeline.write_text("print('doctor v2')", encoding="utf-8")
        self.assertFalse(reusable(prior, self.make_fingerprint(inputs()))[0])

    def test_missing_declared_scene_cannot_be_reused(self):
        record, complete = collect_inputs(self.root, "proteinblender_domain_render", self.root)
        self.assertFalse(complete)
        self.assertIn(None, record["declared"].values())

    def test_missing_repository_cannot_be_reused(self):
        missing = self.root / "repositories" / "Molecular_Animation"
        record, complete = collect_inputs(self.root, "amadeus_doctor", missing)
        self.assertFalse(complete)
        self.assertIn("unverified", record["repository"])

    def test_unchanged_old_frames_are_rejected_after_render(self):
        paths = expected_frames(self.root / "frames", 3)
        paths[0].parent.mkdir()
        for path in paths:
            path.write_bytes(b"old frame")
        before = frame_state(paths)
        with self.assertRaisesRegex(ValueError, "fresh frames"):
            check_fresh_frames(before, paths)
        paths[0].write_bytes(b"new frame")
        with self.assertRaisesRegex(ValueError, "fresh frames"):
            check_fresh_frames(before, paths)
        for path in paths:
            path.write_bytes(b"new frame")
            stamp = before[str(path)][1] + 2_000_000_000
            os.utime(path, ns=(stamp, stamp))
        self.assertEqual(check_fresh_frames(before, paths)["fresh_frames"], 3)

    def test_rendered_frames_are_part_of_resume_evidence(self):
        paths = render_frames(self.root, "blender_workbench")
        self.assertEqual(len(paths), 24)
        paths[0].parent.mkdir(parents=True)
        for path in paths:
            path.write_bytes(b"frame")
        fp = self.make_fingerprint({}, paths)
        prior = self.prior(fp, paths)
        self.assertTrue(reusable(prior, fp)[0])
        paths[12].write_bytes(b"altered frame")
        self.assertFalse(reusable(prior, self.make_fingerprint({}, paths))[0])


if __name__ == "__main__":
    unittest.main()
