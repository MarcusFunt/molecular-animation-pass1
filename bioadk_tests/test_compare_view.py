import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from bioadk.compare_view import build_comparison, verify_comparison
from bioadk.selection import record_selection, selection_is_current
from bioadk.mmcif import prepare_mmcif
from bioadk.residue_mapping import map_residues


from bioadk_tests.discovery_fixture import fixture


@unittest.skipUnless(importlib.util.find_spec("Bio"), "Biopython is required")
class ComparisonTests(unittest.TestCase):
    def test_comparison_uses_pinned_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidates, sources = fixture(root)
            output = root / "comparison"
            manifest = build_comparison(candidates, output, view_options={"sources": sources})
            self.assertTrue(verify_comparison(manifest, directory=output))
            self.assertEqual(len(manifest["candidates"]), 2)
            first = manifest["candidates"][0]
            self.assertEqual(first["missing_regions"], [{"label_asym_id": "A", "begin": 3, "end": 3}])
            scene = json.loads((output / first["scene"]).read_text(encoding="utf-8"))
            self.assertEqual(scene["root"]["children"][0]["params"]["url"],
                             "structures/" + first["coordinate_sha256"] + ".cif")
            (output / "structures" / (first["coordinate_sha256"] + ".cif")).write_text("changed")
            self.assertFalse(verify_comparison(manifest, directory=output))

    def test_missing_source_is_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidates, sources = fixture(root)
            Path(sources["4AKE"]["coordinate"]["path"]).unlink()
            with self.assertRaisesRegex(ValueError, "source|coordinate"):
                build_comparison(candidates, root / "comparison", view_options={"sources": sources})
            self.assertFalse((root / "comparison").exists())

    def test_comparison_hash_changes_with_camera(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidates, sources = fixture(root)
            first = build_comparison(candidates, root / "first", view_options={"sources": sources})
            camera = {"position": [0, 0, 100], "target": [0, 0, 0], "up": [0, 1, 0]}
            second = build_comparison(candidates, root / "second",
                view_options={"sources": sources, "cameras": {"4AKE": camera}})
            self.assertNotEqual(first["comparison_sha256"], second["comparison_sha256"])
            self.assertEqual(second["candidates"][0]["camera"], camera)
            with self.assertRaises(ValueError):
                build_comparison(candidates, root / "bad", view_options={"sources": sources,
                    "cameras": {"4AKE": {"position": [0, 0, float("nan")], "target": [0, 0, 0]}}})

    def test_selection_rechecks_comparison_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = fixture(root)
            build_comparison(metadata, root / "comparison", view_options={"sources": sources})
            intent = {"molecule": "AdK", "organism": "E. coli", "mechanism": "domain motion"}
            candidates = [{"id": m["accession"], **intent} for m in metadata]
            comparison = root / "comparison" / "comparison.json"
            decision = record_selection(intent, candidates, root / "selection.json",
                candidate_metadata=metadata, comparison=comparison, choice="4AKE", chosen_assembly="1",
                reason="reviewed", reviewer="reviewer")
            self.assertTrue(selection_is_current(decision, intent, candidates, candidate_metadata=metadata,
                                                 comparison=comparison))
            coordinate = root / "comparison" / "structures" / (sources["4AKE"]["coordinate"]["sha256"] + ".cif")
            coordinate.write_text("changed", encoding="utf-8")
            self.assertFalse(selection_is_current(decision, intent, candidates, candidate_metadata=metadata,
                                                  comparison=comparison))

    def test_fit_and_missing_annotations_are_bound(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = fixture(root)
            chains = {a: prepare_mmcif(s["coordinate"]["path"], accession=a)["chains"]["A"]
                      for a, s in sources.items()}
            mapping = map_residues(chains["4AKE"], chains["1AKE"])
            sources["4AKE"]["annotations"].append(
                {"label_asym_id": "A", "label_seq_id": 3, "text": "Missing backbone"})
            fit = {"mapping_sha256": mapping["mapping_sha256"],
                   "rotation_row_vector": [[0, 1, 0], [-1, 0, 0], [0, 0, 1]],
                   "translation_angstrom": [1, 2, 3]}
            manifest = build_comparison(metadata, root / "comparison", view_options={"sources": sources,
                "mappings": [mapping], "fits": {"4AKE": {"reference_accession": "1AKE", "fit": fit}}})
            candidate = manifest["candidates"][0]
            self.assertEqual(candidate["annotations"][1]["visibility"], "unobserved")
            self.assertEqual(candidate["fit_transform"]["rotation"], [0, 1, 0, -1, 0, 0, 0, 0, 1])
            self.assertEqual(manifest["mapping_sha256"], [mapping["mapping_sha256"]])
            scene = json.loads((root / "comparison" / candidate["scene"]).read_text(encoding="utf-8"))
            self.assertNotIn("Missing backbone", json.dumps(scene))
            fit["rotation_row_vector"][0][0] = 4
            with self.assertRaisesRegex(ValueError, "rotation"):
                build_comparison(metadata, root / "bad", view_options={"sources": sources, "mappings": [mapping],
                    "fits": {"4AKE": {"reference_accession": "1AKE", "fit": fit}}})


if __name__ == "__main__":
    unittest.main()
