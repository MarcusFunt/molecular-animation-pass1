import copy
import unittest

from bioadk import contracts


ASSET = {
    "schema_version": 1,
    "id": "pdb:4AKE",
    "source": "pdb",
    "accession": "4AKE",
    "source_version": "recorded local file",
    "original_url": "https://www.rcsb.org/structure/4AKE",
    "citation": "RCSB PDB 4AKE",
    "rights": "unresolved",
    "file_hash": "a" * 64,
    "media_type": "chemical/x-mmcif",
    "identity": "adenylate kinase",
    "units": "angstrom",
    "created_at": "2026-12-15",
}


class ContractTests(unittest.TestCase):
    def test_asset_validation_rejects_bad_units_version_and_unknown_fields(self):
        validate = getattr(contracts, "validate", None)
        self.assertTrue(callable(validate), "record validation must be implemented")
        self.assertEqual(validate("asset", ASSET), ASSET)
        for field, value in (("units", "nanometer"), ("schema_version", 2),
                             ("id", ""), ("file_hash", "not-a-hash")):
            record = copy.deepcopy(ASSET)
            record[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate("asset", record)
        record = dict(ASSET, silently_ignored_critical_field=True)
        with self.assertRaises(ValueError):
            validate("asset", record)

    def test_camera_and_mapping_invalidate_only_dependent_stages(self):
        identities = getattr(contracts, "stage_identities", None)
        self.assertTrue(callable(identities), "dependency identities must be implemented")
        args = dict(asset_hashes={"primary": "a" * 64, "unrelated": "b" * 64},
                    selected_assets=["primary"], mapping={"chain": "A"},
                    preparation={"algorithm": "v1"},
                    motion={"evidence": "modeled"}, camera={"angle": 0},
                    render={"engine": "workbench"}, tools={"blender": "5.2.4"})
        initial = identities(**args)
        camera = identities(**dict(args, camera={"angle": 1}))
        changed_mapping = identities(**dict(args, mapping={"chain": "B"}))
        unrelated = identities(**dict(args, asset_hashes={"primary": "a" * 64,
                                                          "unrelated": "c" * 64}))
        for name in ("source", "prepared", "motion", "scientific_review"):
            self.assertEqual(initial[name], camera[name], name)
        for name in ("scene", "render", "visual_review"):
            self.assertNotEqual(initial[name], camera[name], name)
        self.assertEqual(initial["source"], changed_mapping["source"])
        for name in ("prepared", "motion", "scene", "render", "scientific_review", "visual_review"):
            self.assertNotEqual(initial[name], changed_mapping[name], name)
        self.assertEqual(initial, unrelated)
        with self.assertRaises(ValueError):
            identities(**dict(args, selected_assets=["missing"]))

    def test_motion_shot_and_review_require_meaningful_references(self):
        validate = contracts.validate
        shot = {"schema_version": 1, "id": "shot-1", "learning_goal": "test motion",
                "asset_ids": ["asset-1"], "motion_id": "motion-1", "camera": {},
                "frame_start": 1, "frame_end": 24, "fps": 24,
                "review_requirements": ["scientific", "visual"], "created_at": "2026-12-15"}
        validate("shot", shot)
        for changes in ({"asset_ids": []}, {"frame_end": 0}, {"fps": 0},
                        {"review_requirements": ["visual"]}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate("shot", dict(shot, **changes))
        motion = {"schema_version": 1, "id": "motion-1", "type": "mapped_transition",
                  "evidence": "modeled", "reference_frame": "core", "source_ids": ["asset-1"],
                  "phases": [{"id": "transition"}], "timing": {}, "limitations": ["not measured"],
                  "created_at": "2026-12-15"}
        validate("motion", motion)
        for changes in ({"source_ids": []}, {"evidence": "proven"}, {"phases": []}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate("motion", dict(motion, **changes))

    def test_prepared_sources_require_matching_hashes(self):
        validate = contracts.validate
        prepared = {"schema_version": 1, "id": "prepared-1", "source_ids": ["pdb:4AKE"],
                    "source_hashes": {"pdb:4AKE": "a" * 64}, "mapping": {"chain": "A"},
                    "units": "angstrom", "transforms": [], "steps": ["selection"],
                    "created_at": "2026-12-15"}
        validate("prepared", prepared)
        for changes in ({"source_hashes": {}}, {"source_hashes": {"pdb:4AKE": "bad"}},
                        {"source_ids": []}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate("prepared", dict(prepared, **changes))

    def test_candidate_and_render_job_reject_unknown_state_and_invalid_identity(self):
        candidate = {"schema_version": 1, "id": "candidate-1", "query": {"molecule": "AdK"},
                     "source": "pdb", "asset_id": "pdb:4AKE", "rank_components": {},
                     "validation_state": "unverified", "reasons": ["possible match"],
                     "warnings": ["review required"], "intended_use": "modeled transition",
                     "created_at": "2026-12-15"}
        contracts.validate("candidate", candidate)
        with self.assertRaises(ValueError):
            contracts.validate("candidate", dict(candidate, validation_state="approved by algorithm"))
        job = {"schema_version": 1, "id": "job-1", "shot_hash": "a" * 64, "profile": {},
               "application_versions": {}, "device": "unverified", "output_dir": "output",
               "frames": [1, 2], "status": "pending", "created_at": "2026-12-15"}
        contracts.validate("job", job)
        for changes in ({"shot_hash": "bad"}, {"frames": []}, {"frames": [2, 1]}, {"status": "approved"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                contracts.validate("job", dict(job, **changes))


if __name__ == "__main__":
    unittest.main()
