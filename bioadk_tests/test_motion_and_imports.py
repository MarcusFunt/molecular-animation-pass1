import json
from pathlib import Path
import tempfile
import unittest

from bioadk.importers import load_import_manifest, register_cellpack, register_nih3d
from bioadk.motion import evaluate_controller, validate_controller
from bioadk.rendering import validate_profile, validate_exr
from bioadk.worker import sha256_file


def pose(x=0, angle=0):
    return {"translation_angstrom":[x,0,0],"rotation_degrees":[angle,0,0]}


def gait():
    return {"schema_version":1,"id":"gait","frame_start":1,"frame_end":8,"cycle_frames":4,
        "cycles":2,"evidence":"illustrative","reference_frame":"track",
        "cycle_displacement":{"head":[10,0,0]},"cycle_rotation_degrees":{"head":[20,0,0]},
        "phases":[{"name":"step","start_fraction":0,"end_fraction":1,
            "components":{"head":{"from":pose(),"to":pose(10,20)}},"contacts":{"head":True}}]}


class MotionAndImportTests(unittest.TestCase):
    def test_repeated_motion_has_continuous_seam(self):
        c = validate_controller(gait())
        self.assertEqual(evaluate_controller(c,4)["transforms"],evaluate_controller(c,5)["transforms"])
        self.assertEqual(evaluate_controller(c,8)["transforms"]["head"],pose(20,40)|{"contact":True})
        c["cycle_displacement"]["head"][0] = 9
        with self.assertRaises(ValueError):
            validate_controller(c)

    def test_profiles_reject_implicit_fallback_and_bad_masters(self):
        profile = dict(engine="CYCLES",width=640,height=360,fps=24,samples=16,device="CPU",master_exr=True)
        self.assertEqual(validate_profile(profile),profile)
        with self.assertRaises(ValueError):
            validate_profile(profile|{"device":"AUTO"})
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"frame.exr"
            p.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                validate_exr(p)

    def test_local_mesh_and_cellpack_imports_are_hash_checked(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mesh = root/"model.stl"
            mesh.write_text("solid test\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\n"
                "vertex 1 0 0\nvertex 0 1 0\nendloop\nendfacet\nendsolid test\n")
            manifest = root/"nih.json"
            kw = dict(url="https://3d.nih.gov/entries/example",license_name="CC BY 4.0",
                      attribution="Test fixture",angstrom_per_unit=1)
            register_nih3d(mesh,manifest,**kw)
            self.assertEqual(load_import_manifest(manifest,sha256_file(manifest))["source"]["provider"],"nih3d")
            result = root/"result.json"
            result.write_text(json.dumps({"cytoplasme":{"ingredients":{"a":{"name":"a",
                "results":[[[1,2,3],[1,0,0,0]]]}}}}))
            cp = root/"cellpack.json"
            register_cellpack(result,{"a":{"path":"model.stl","angstrom_per_unit":2}},cp,**kw)
            data = load_import_manifest(cp,sha256_file(cp))
            self.assertEqual(data["instances"][0]["position_angstrom"],[1,2,3])
            mesh.write_text("changed")
            with self.assertRaises(ValueError):
                load_import_manifest(cp,sha256_file(cp))

    def test_cellpack_rejects_bad_rotation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mesh = root/"model.stl"
            mesh.write_text("solid test\nendsolid test\n")
            result = root/"result.json"
            result.write_text(json.dumps({"name":"a","results":[[[0,0,0],[0,0,0,0]]]}))
            with self.assertRaisesRegex(ValueError,"quaternion"):
                register_cellpack(result,{"a":{"path":"model.stl","angstrom_per_unit":1}},
                    root/"out.json",url="https://example.org",
                    license_name="test",attribution="test",angstrom_per_unit=1)


if __name__ == "__main__":
    unittest.main()
