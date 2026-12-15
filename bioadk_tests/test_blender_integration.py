import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from bioadk.preparation import prepare_transition
from bioadk import rendering
from bioadk.worker import atomic_json, run_worker, sha256_file
from test_preparation import FIRST, SECOND, model


BLENDER = os.environ.get("BIOADK_BLENDER")


def request(out, job, operation, manifest, artifact):
    return {"schema_version": 1, "job_id": job, "operation": operation,
            "input_manifest": str(manifest) if manifest else None,
            "output_dir": str(out), "required_artifacts": [artifact],
            "profile_id": "native-5.2"}


@unittest.skipUnless(BLENDER and Path(BLENDER).is_file(), "set BIOADK_BLENDER to run Blender integration")
class BlenderIntegrationTests(unittest.TestCase):
    def test_build_reopen_and_compare_evaluated_coordinates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / "out"
            source = root / "path.pdb"
            source.write_text(model(1, FIRST) + model(2, SECOND), encoding="ascii")
            prepared = root / "prepared.json"
            atomic_json(prepared, prepare_transition(source, chain="A"))
            run_worker(request(out, "probe", "probe", None, "environment.json"), BLENDER, timeout=90)
            env = json.loads((out / "environment.json").read_text(encoding="utf-8"))
            self.assertTrue(env["scene_operation"]["passed"])
            manifest = root / "build.json"
            atomic_json(manifest, {"schema_version": 1, "prepared_path": str(prepared),
                                  "prepared_sha256": sha256_file(prepared), "fps": 24,
                                  "render": {"width": 320, "height": 180}, "scale": 0.1})
            run_worker(request(out, "build", "build", manifest, "scene.blend"), BLENDER, timeout=90)
            scene = out / "scene.blend"
            inspection = root / "inspect.json"
            atomic_json(inspection, {"schema_version": 1, "prepared_path": str(prepared),
                                     "prepared_sha256": sha256_file(prepared), "scene_path": str(scene),
                                     "scene_sha256": sha256_file(scene), "frames": [1, 2],
                                     "tolerance_scene_units": 0.00001})
            run_worker(request(out, "inspect", "inspect", inspection, "inspection.json"), BLENDER, timeout=90)
            report = json.loads((out / "inspection.json").read_text(encoding="utf-8"))
            self.assertTrue(report["passed"])
            self.assertEqual(report["sampled_frames"], [1, 2])
            self.assertLess(report["max_coordinate_error_scene_units"], 0.00001)

            relocated = root / "relocated"
            relocated.mkdir()
            relocated_scene = relocated / "scene.blend"
            relocated_prepared = relocated / "prepared.json"
            shutil.copy2(scene, relocated_scene)
            shutil.copy2(prepared, relocated_prepared)
            relocated_manifest = relocated / "inspect-manifest.json"
            atomic_json(relocated_manifest, {"schema_version": 1, "prepared_path": str(relocated_prepared),
                "prepared_sha256": sha256_file(relocated_prepared), "scene_path": str(relocated_scene),
                "scene_sha256": sha256_file(relocated_scene), "frames": [1, 2],
                "tolerance_scene_units": 0.00001})
            run_worker(request(relocated, "inspect-relocated", "inspect", relocated_manifest, "inspection.json"),
                       BLENDER, timeout=90)
            portable = json.loads((relocated / "inspection.json").read_text(encoding="utf-8"))
            self.assertTrue(portable["passed"])
            self.assertEqual(portable["external_dependencies"], [])

            render_sequence = getattr(rendering, "render_sequence", None)
            self.assertTrue(callable(render_sequence), "resumable Blender rendering must be implemented")
            profile = {"engine": "BLENDER_WORKBENCH", "width": 160, "height": 90, "fps": 24}
            render_dir = root / "frames"
            first = render_sequence(scene, render_dir, [1, 2], profile, BLENDER, "native-5.2")
            self.assertEqual(first["rendered_frames"], [1, 2])
            self.assertEqual(first["reused_frames"], [])
            frame_two = render_dir / "frame_0002.png"
            frame_two.write_bytes(frame_two.read_bytes()[:64])
            resumed = render_sequence(scene, render_dir, [1, 2], profile, BLENDER, "native-5.2")
            self.assertEqual(resumed["reused_frames"], [1])
            self.assertEqual(resumed["rendered_frames"], [2])
            changed = render_sequence(scene, render_dir, [1, 2], dict(profile, width=162), BLENDER, "native-5.2")
            self.assertEqual(changed["reused_frames"], [])
            self.assertEqual(changed["rendered_frames"], [1, 2])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools are required")
    def test_pilot_records_unreviewed_scientific_and_visual_decisions(self):
        from bioadk import pilot
        run = getattr(pilot, "run_pilot", None)
        self.assertTrue(callable(run), "pilot orchestration must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp, "repo")
            assets = root / "assets"
            assets.mkdir(parents=True)
            real_assets = Path(__file__).resolve().parents[1] / "assets"
            for name in ("4AKE.cif", "1AKE.cif", "adk_relaxed_ca.pdb"):
                shutil.copy2(real_assets / name, assets / name)
            out = Path(temp, "pilot")
            report = run(out, root=root, blender=BLENDER, ffmpeg=shutil.which("ffmpeg"),
                         ffprobe=shutil.which("ffprobe"), width=160, height=90)
            self.assertEqual(report["technical_status"], "passed")
            self.assertEqual(report["scientific_review"], "unreviewed")
            self.assertEqual(report["visual_review"], "unreviewed")
            self.assertTrue((out / "review.mp4").is_file())
            self.assertTrue((out / "jobs" / "scene.blend").is_file())
            science = json.loads((out / "scientific-review.json").read_text(encoding="utf-8"))
            self.assertEqual(science["decision"], "unreviewed")
            self.assertIn("modeled", science["observations"][0].lower())
            with self.assertRaises((ValueError, FileExistsError)):
                run(out, root=root, blender=BLENDER, ffmpeg=shutil.which("ffmpeg"),
                    ffprobe=shutil.which("ffprobe"), width=160, height=90)
            (assets / "4AKE.cif").write_text("data_replaced\n", encoding="ascii")
            with self.assertRaises(ValueError):
                run(Path(temp, "tampered"), root=root, blender=BLENDER, ffmpeg=shutil.which("ffmpeg"),
                    ffprobe=shutil.which("ffprobe"), width=160, height=90)

    def test_camera_fits_extremes_and_transformed_objects_fail_inspection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "path.pdb"
            first = [(0., 0., 0.), (0., 0., 3.8), (0., 0., 7.6)]
            second = [(0., 0., 0.), (0.1, 0., 3.8), (0., 0., 7.6)]
            source.write_text(model(1, first) + model(2, second), encoding="ascii")
            prepared = root / "prepared.json"
            atomic_json(prepared, prepare_transition(source, chain="A"))
            build = root / "build.json"
            atomic_json(build, {"schema_version": 1, "prepared_path": str(prepared),
                                "prepared_sha256": sha256_file(prepared), "fps": 24,
                                "render": {"width": 320, "height": 180}, "scale": 0.1})
            jobs = root / "jobs"
            run_worker(request(jobs, "build", "build", build, "scene.blend"), BLENDER, timeout=90)
            scene = jobs / "scene.blend"

            def inspect(scene_path, directory):
                directory.mkdir()
                manifest = directory / "input.json"
                atomic_json(manifest, {"schema_version": 1, "prepared_path": str(prepared),
                    "prepared_sha256": sha256_file(prepared), "scene_path": str(scene_path),
                    "scene_sha256": sha256_file(scene_path), "frames": [1, 2],
                    "tolerance_scene_units": 0.00001})
                run_worker(request(directory, "inspect", "inspect", manifest, "inspection.json"), BLENDER, timeout=90)
                return json.loads((directory / "inspection.json").read_text(encoding="utf-8"))

            report = inspect(scene, root / "valid")
            for kind in ("object", "parent"):
                altered = root / f"altered-{kind}.blend"
                expression = ("import bpy; "
                    f"bpy.ops.wm.open_mainfile(filepath={str(scene)!r}); "
                    "obj=bpy.data.objects['BioADK_CA']; " +
                    ("obj.location.x=1.0; " if kind == "object" else
                     "parent=bpy.data.objects.new('parent',None); bpy.context.scene.collection.objects.link(parent); obj.parent=parent; parent.location.x=1.0; ") +
                    f"bpy.ops.wm.save_as_mainfile(filepath={str(altered)!r})")
                proc = subprocess.run([BLENDER, "--background", "--factory-startup", "--python-exit-code", "1",
                                       "--python-expr", expression], capture_output=True, text=True, timeout=90)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                with self.subTest(kind=kind), self.assertRaises(RuntimeError):
                    inspect(altered, root / f"inspect-{kind}")
            self.assertGreaterEqual(report["camera_framing"]["minimum_margin_fraction"], 0.03)


if __name__ == "__main__":
    unittest.main()
