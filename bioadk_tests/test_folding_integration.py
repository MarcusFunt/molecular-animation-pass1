import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from bioadk.worker import atomic_json, run_worker, sha256_file


SCIENCE = os.environ.get("BIOADK_SCIENCE_PYTHON")
SOURCE = os.environ.get("BIOADK_CHIGNOLIN_DIR")
BLENDER = os.environ.get("BIOADK_BLENDER")


@unittest.skipUnless(SCIENCE and SOURCE and BLENDER and Path(SCIENCE).is_file()
                     and Path(SOURCE, "nvt_prod_2.xtc").is_file() and Path(BLENDER).is_file(),
                     "set BIOADK_SCIENCE_PYTHON, BIOADK_CHIGNOLIN_DIR and BIOADK_BLENDER")
class FoldingIntegrationTests(unittest.TestCase):
    def test_extract_real_trajectory_with_times_and_reopen_simulated_scene(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp, "folding")
            process = subprocess.run([SCIENCE, "-m", "bioadk.folding_extract", "--source-dir", SOURCE,
                                      "--output", str(output)], capture_output=True, text=True, timeout=180)
            self.assertEqual(process.returncode, 0, process.stderr)
            prepared_path = output / "prepared.json"
            prepared = json.loads(prepared_path.read_text(encoding="utf-8"))
            analysis = json.loads((output / "analysis.json").read_text(encoding="utf-8"))
            self.assertEqual(prepared["evidence"], "simulated")
            self.assertEqual(len(prepared["coordinates"]), 151)
            self.assertEqual(prepared["source_frame_indices"][0], 0)
            self.assertEqual(prepared["source_frame_indices"][-1], 150)
            self.assertEqual(prepared["physical_times_ps"][0], 0)
            self.assertEqual(prepared["physical_times_ps"][-1], 15000)
            self.assertEqual(len(prepared["source_atom_indices"]), 10)
            self.assertEqual(len(prepared["coordinate_mappings"]), 151)
            for frame, mapping in zip(prepared["coordinates"], prepared["coordinate_mappings"]):
                rotation, translation = mapping["rotation_row_vector"], mapping["translation_angstrom"]
                for actual, raw, correction in zip(frame, mapping["source_coordinates_angstrom"],
                                                   mapping["periodic_corrections_angstrom"]):
                    xyz = [a + b for a, b in zip(raw, correction)]
                    reconstructed = [sum(xyz[k] * rotation[k][j] for k in range(3)) + translation[j]
                                     for j in range(3)]
                    self.assertLess(max(abs(a - b) for a, b in zip(actual, reconstructed)), 1e-6)
            self.assertGreater(analysis["samples"][0]["rmsd_angstrom"], 4)
            self.assertLess(analysis["samples"][-1]["rmsd_angstrom"], 2)
            self.assertGreaterEqual(analysis["samples"][-1]["native_contact_fraction"], 0.75)
            self.assertTrue((output / "analysis.png").is_file())
            display = json.loads((output / "display-prepared.json").read_text(encoding="utf-8"))
            continuity = json.loads((output / "display-continuity.json").read_text(encoding="utf-8"))
            self.assertEqual(len(display["coordinates"]), 240)
            self.assertEqual(sum(f is not None for f in display["source_frame_indices"]), 120)
            self.assertEqual(continuity["display_continuity_warnings"], [])
            self.assertTrue(continuity["nonlocal_screen_passed"])
            jobs = output / "jobs"
            jobs.mkdir()
            manifest = output / "build.json"
            atomic_json(manifest, {"schema_version": 1, "prepared_path": str(prepared_path),
                                   "prepared_sha256": sha256_file(prepared_path), "fps": 24,
                                   "render": {"width": 160, "height": 90}, "scale": 0.1})
            request = {"schema_version": 1, "job_id": "fold-build", "operation": "build",
                       "input_manifest": str(manifest), "output_dir": str(jobs),
                       "required_artifacts": ["scene.blend"], "profile_id": "native-5.2"}
            run_worker(request, BLENDER, timeout=120)
            scene = jobs / "scene.blend"
            inspection = output / "inspect.json"
            atomic_json(inspection, {"schema_version": 1, "prepared_path": str(prepared_path),
                                     "prepared_sha256": sha256_file(prepared_path), "scene_path": str(scene),
                                     "scene_sha256": sha256_file(scene), "frames": [1, 76, 151],
                                     "tolerance_scene_units": 0.00001})
            run_worker(dict(request, job_id="fold-inspect", operation="inspect", input_manifest=str(inspection),
                            required_artifacts=["inspection.json"]), BLENDER, timeout=120)
            report = json.loads((jobs / "inspection.json").read_text(encoding="utf-8"))
            self.assertTrue(report["passed"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools are required")
    def test_folding_shot_produces_reviewable_full_interval_package(self):
        from bioadk import folding
        run = getattr(folding, "run_folding", None)
        self.assertTrue(callable(run), "folding shot orchestration must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp, "shot")
            report = run(output, source_dir=SOURCE, science_python=SCIENCE, blender=BLENDER,
                         ffmpeg=shutil.which("ffmpeg"), ffprobe=shutil.which("ffprobe"), width=160, height=90)
            self.assertEqual(report["technical_status"], "passed")
            self.assertEqual(report["frame_count"], 240)
            self.assertAlmostEqual(report["duration_seconds"], 240 / 24)
            self.assertFalse(report["continuity_warnings"])
            self.assertTrue(report["source_continuity_warnings"])
            self.assertEqual(report["scientific_review"], "unreviewed")
            self.assertEqual(report["visual_review"], "unreviewed")
            self.assertTrue((output / "review.mp4").is_file())
            self.assertTrue((output / "analysis.png").is_file())


if __name__ == "__main__":
    unittest.main()
