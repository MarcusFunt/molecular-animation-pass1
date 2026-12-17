import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from bioadk.release_status import latest_production_review, verify_master_index


def write_review(folder, name, artifact, created, decision="needs work", kind="visual"):
    record = {
        "schema_version": 1,
        "id": name,
        "review_type": kind,
        "reviewer": "Reviewer",
        "artifact_hash": artifact,
        "decision": decision,
        "observations": ["Reviewed."],
        "unresolved_issues": [],
        "created_at": created,
    }
    path = folder / f"production-visual-review-{name}.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


class ProductionReviewTests(unittest.TestCase):
    def test_selects_latest_current_review_and_preserves_history(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            old = write_review(folder, "old", "a" * 64, "2026-01-03T00:00:00+00:00")
            write_review(folder, "first", "b" * 64, "2026-01-01T00:00:00+00:00")
            latest = write_review(folder, "latest", "b" * 64, "2026-01-02T00:00:00+00:00", "approved")
            review, path = latest_production_review(folder, "visual", "b" * 64)
            self.assertEqual((review["decision"], path), ("approved", latest))
            self.assertTrue(old.is_file())
            self.assertIsNone(latest_production_review(folder, "visual", "c" * 64))

    def test_rejects_malformed_current_or_ambiguous_reviews(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            write_review(folder, "first", "b" * 64, "2026-01-01T00:00:00")
            with self.assertRaisesRegex(ValueError, "timestamp"):
                latest_production_review(folder, "visual", "b" * 64)
            write_review(folder, "first", "b" * 64, "2026-01-01T00:00:00+00:00")
            write_review(folder, "second", "b" * 64, "2026-01-01T00:00:00+00:00")
            with self.assertRaisesRegex(ValueError, "multiple"):
                latest_production_review(folder, "visual", "b" * 64)

    def test_rejects_wrong_review_type(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            write_review(folder, "wrong", "b" * 64, "2026-01-01T00:00:00+00:00", kind="scientific")
            with self.assertRaisesRegex(ValueError, "type mismatch"):
                latest_production_review(folder, "visual", "b" * 64)


class MasterIndexTests(unittest.TestCase):
    def test_requires_complete_ordered_index_and_checks_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / "masters").mkdir()
            data = b"master"
            (folder / "masters" / "frame_0001.exr").write_bytes(data)
            frame = {"frame": 1, "master_exr": "frame_0001.exr", "master_bytes": len(data),
                     "master_sha256": hashlib.sha256(data).hexdigest()}
            index = {"frames": [frame]}
            storage = {"frame_count": 1, "directory": "masters", "storage": "Git LFS", "bytes": len(data)}
            media = {"frame_count": 1}
            verify_master_index(folder, index, storage, media, verify_hashes=True)
            with self.assertRaisesRegex(ValueError, "coverage"):
                verify_master_index(folder, index, storage, {"frame_count": 2}, verify_hashes=True)
            frame["master_exr"] = "../outside.exr"
            with self.assertRaisesRegex(ValueError, "invalid master index"):
                verify_master_index(folder, index, storage, media, verify_hashes=True)
            frame["master_exr"] = "frame_0001.exr"
            (folder / "masters" / "frame_0001.exr").write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                verify_master_index(folder, index, storage, media, verify_hashes=True)


if __name__ == "__main__":
    unittest.main()
