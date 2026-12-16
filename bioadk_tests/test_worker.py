import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from bioadk import worker


class WorkerContractTests(unittest.TestCase):
    def test_request_rejects_bad_versions_operations_paths_and_job_ids(self):
        validate = getattr(worker, "validate_request", None)
        self.assertTrue(callable(validate), "worker request validation must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp, "input.json")
            manifest.write_text("{}", encoding="utf-8")
            request = {"schema_version": 1, "job_id": "job-01", "operation": "build",
                       "input_manifest": str(manifest), "output_dir": str(Path(temp, "out")),
                       "required_artifacts": ["scene.blend"], "profile_id": "native-5.2"}
            self.assertEqual(validate(request), request)
            for changes in ({"schema_version": 2}, {"job_id": "../escape"},
                            {"operation": "execute"}, {"input_manifest": str(manifest) + ".missing"},
                            {"required_artifacts": ["../escape"]}, {"output_dir": "relative"}):
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    validate(dict(request, **changes))

    def test_result_rejects_tampered_missing_and_outside_artifacts(self):
        verify = getattr(worker, "verify_result", None)
        self.assertTrue(callable(verify), "worker result verification must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp, "out")
            out.mkdir()
            artifact = out / "scene.blend"
            artifact.write_bytes(b"valid artifact")
            request = {"schema_version": 1, "job_id": "job-01", "operation": "build",
                       "input_manifest": str(Path(temp, "manifest.json")), "output_dir": str(out),
                       "required_artifacts": ["scene.blend"], "profile_id": "native-5.2"}
            result = {"schema_version": 1, "job_id": "job-01", "operation": "build",
                      "profile_id": "native-5.2", "status": "succeeded", "runtime": {
                          "executable": "blender", "blender_version": "5.2.4", "build_hash": "test",
                          "python_version": "3.13", "platform": "test", "enabled_extensions": []},
                      "warnings": [], "artifacts": [{"path": "scene.blend", "sha256":
                          hashlib.sha256(b"valid artifact").hexdigest()}]}
            self.assertEqual(verify(request, result, 0), result)
            for changes in ({"schema_version": True}, {"runtime": {}}, {"warnings": "missing"}):
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    verify(request, dict(result, **changes), 0)
            artifact.write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                verify(request, result, 0)
            artifact.unlink()
            with self.assertRaises(ValueError):
                verify(request, result, 0)
            bad = json.loads(json.dumps(result))
            bad["artifacts"][0]["path"] = "../outside"
            with self.assertRaises(ValueError):
                verify(request, bad, 0)
            with self.assertRaises(ValueError):
                verify(request, result, 1)


if __name__ == "__main__":
    unittest.main()
