"""Regression tests for scientific identity and provenance boundaries."""

import hashlib
import importlib.util
import math
from pathlib import Path
import tempfile
import unittest

from bioadk.api import select_candidates
from bioadk.compare_view import build_comparison
from bioadk.mmcif import prepare_mmcif
from bioadk.rcsb_metadata import seal_candidate_record
from bioadk.residue_mapping import map_residues
from bioadk.selection import record_selection
from bioadk.structure_mapping import align_trace
from bioadk.structure_quality import assess_candidate
from bioadk_tests.discovery_fixture import CIF, fixture
from bioadk_tests.test_mmcif_discovery import CIF as MODEL_CIF


def evidence(accession="4AKE", entities=None):
    if entities is None:
        entities = [{"entity_id": "1", "description": "Alpha",
                     "organisms": [{"name": "Homo sapiens"}], "label_asym_ids": ["A"]}]
    return seal_candidate_record({"schema_version": 1, "accession": accession, "status": "available",
        "retrieved_at": "2026-12-16T00:00:00+00:00", "entry": {"methods": ["X-RAY DIFFRACTION"]},
        "polymer_entities": entities, "assemblies": [{"assembly_id": "1",
            "polymer_entity_copy_counts": {"1": 1}, "known_entity_copy_counts": {"1": 1}}]})


def long_fixture(root):
    _, sources = fixture(root)
    sequence = "ACDEFGHIKLMNPQRSTVWYACDE"
    names = dict(zip("ACDEFGHIKLMNPQRSTVWY",
        "ALA CYS ASP GLU PHE GLY HIS ILE LYS LEU MET ASN PRO GLN ARG SER THR VAL TRP TYR".split()))
    old_seq = "1 1 ALA\n1 2 CYS\n1 3 ASP\n1 4 GLU"
    seq = "\n".join(f"1 {i} {names[aa]}" for i, aa in enumerate(sequence, 1))
    old_atoms = ("A X 1 1 10 ? ALA CA . 1.0 0 0 0\nA X 1 2 11 A CYS CA . 1.0 1 0 0\n"
                 "A X 1 4 13 ? GLU CA . 1.0 3 0 0")
    ops = ("loop_\n_pdbx_struct_oper_list.id\n" +
        "".join(f"_pdbx_struct_oper_list.matrix[{i}][{j}]\n" for i in range(1, 4) for j in range(1, 4)) +
        "".join(f"_pdbx_struct_oper_list.vector[{i}]\n" for i in range(1, 4)) +
        "1 1 0 0 0 1 0 0 0 1 0 0 0\n")
    for accession, source in sources.items():
        offset = (1, 2, 3) if accession == "4AKE" else (0, 0, 0)
        atoms = []
        for i, aa in enumerate(sequence, 1):
            if i == 3:
                continue
            xyz = (3.8 * i + offset[0], 2 * math.sin(i * 0.7) + offset[1],
                   2 * math.cos(i * 0.7) + offset[2])
            atoms.append(f"A X 1 {i} {i} ? {names[aa]} CA . 1.0 " + " ".join(map(str, xyz)))
        cif = (CIF.replace("4AKE", accession).replace("code_can ACDE", "code_can " + sequence)
               .replace(old_seq, seq).replace(old_atoms, "\n".join(atoms))
               .replace("loop_\n_atom_site.label_asym_id", ops + "loop_\n_atom_site.label_asym_id"))
        path = Path(source["coordinate"]["path"])
        path.write_text(cif, encoding="utf-8")
        source["coordinate"]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return [evidence(a) for a in ("4AKE", "1AKE")], sources


class SelectionProvenanceTests(unittest.TestCase):
    def test_cross_entity_labels_cannot_support_selection(self):
        record = evidence(entities=[
            {"entity_id": "1", "description": "Alpha", "organisms": [{"name": "Mus musculus"}]},
            {"entity_id": "2", "description": "Beta", "organisms": [{"name": "Homo sapiens"}]}])
        intent = {"molecule": "Alpha", "organism": "Homo sapiens", "mechanism": "reviewed state"}
        candidates = [{"id": "4AKE", **intent}]
        result = select_candidates(intent, candidates, candidate_metadata=[record])
        self.assertEqual(result["status"], "selection_needed")
        self.assertEqual(result["candidate_evidence"]["4AKE"]["matching_entity_ids"], [])
        with tempfile.TemporaryDirectory() as temp, self.assertRaises(ValueError):
            record_selection(intent, candidates, Path(temp) / "selection.json", candidate_metadata=[record],
                choice="4AKE", chosen_assembly="1", reason="reviewed", reviewer="R")

    def test_multiple_matching_entities_require_an_explicit_assembly_member(self):
        record = evidence(entities=[
            {"entity_id": "1", "description": "Alpha", "organisms": [{"name": "Homo sapiens"}]},
            {"entity_id": "2", "description": "Alpha", "organisms": [{"name": "Homo sapiens"}]}])
        intent = {"molecule": "Alpha", "organism": "Homo sapiens", "mechanism": "reviewed state"}
        candidates = [{"id": "4AKE", **intent}]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            with self.assertRaisesRegex(ValueError, "entity"):
                record_selection(intent, candidates, path / "ambiguous.json", candidate_metadata=[record],
                    choice="4AKE", chosen_assembly="1", reason="reviewed", reviewer="R")
            with self.assertRaisesRegex(ValueError, "assembly"):
                record_selection(intent, candidates, path / "missing.json", candidate_metadata=[record],
                    choice="4AKE", chosen_entity="2", chosen_assembly="1", reason="reviewed", reviewer="R")
            selected = record_selection(intent, candidates, path / "selected.json", candidate_metadata=[record],
                choice="4AKE", chosen_entity="1", chosen_assembly="1", reason="reviewed", reviewer="R")
            self.assertEqual(selected["decision"]["polymer_entity_id"], "1")

    def test_selection_rejects_assessment_from_other_coordinate_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = long_fixture(root)
            comparison = root / "comparison"
            build_comparison(metadata, comparison, view_options={"sources": sources})
            assessments = []
            for record in metadata:
                prepared = prepare_mmcif(sources[record["accession"]]["coordinate"]["path"],
                                         accession=record["accession"])
                if record["accession"] == "4AKE":
                    prepared["source_sha256"] = "a" * 64
                assessments.append(assess_candidate(record, prepared))
            intent = {"molecule": "Alpha", "organism": "Homo sapiens", "mechanism": "reviewed state"}
            candidates = [{"id": r["accession"], **intent} for r in metadata]
            with self.assertRaisesRegex(ValueError, "coordinate|source"):
                record_selection(intent, candidates, root / "selection.json", candidate_metadata=metadata,
                    assessments=assessments, comparison=comparison / "comparison.json", choice="4AKE",
                    chosen_assembly="1", reason="reviewed", reviewer="R")

    @unittest.skipUnless(importlib.util.find_spec("Bio"), "Biopython is required")
    def test_explicitly_unmet_shot_requirement_blocks_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = long_fixture(root)
            candidate = metadata[0]
            prepared = prepare_mmcif(sources["4AKE"]["coordinate"]["path"], accession="4AKE",
                                     assembly="1", assembly_from_deposited=True)
            assessment = assess_candidate(candidate, prepared,
                requirements={"assembly_id": "1", "required_chain_ids": ["Z"]})
            intent = {"molecule": "Alpha", "organism": "Homo sapiens", "mechanism": "reviewed state"}
            with self.assertRaisesRegex(ValueError, "requirement|unmet"):
                record_selection(intent, [{"id": "4AKE", **intent}], root / "selection.json",
                    candidate_metadata=[candidate], assessments=[assessment], choice="4AKE",
                    chosen_assembly="1", reason="reviewed", reviewer="R")

    @unittest.skipUnless(importlib.util.find_spec("Bio"), "Biopython is required")
    def test_selection_rechecks_assessment_trace_against_pinned_coordinates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = long_fixture(root)
            comparison = root / "comparison"
            build_comparison(metadata, comparison, view_options={"sources": sources})
            assessments = []
            for record in metadata:
                prepared = prepare_mmcif(sources[record["accession"]]["coordinate"]["path"],
                    accession=record["accession"], assembly="1", assembly_from_deposited=True)
                if record["accession"] == "4AKE":
                    prepared["chains"]["A"]["residues"][0]["coordinate_angstrom"][0] += 100
                assessments.append(assess_candidate(record, prepared))
            intent = {"molecule": "Alpha", "organism": "Homo sapiens", "mechanism": "reviewed state"}
            candidates = [{"id": r["accession"], **intent} for r in metadata]
            with self.assertRaisesRegex(ValueError, "trace|coordinate"):
                record_selection(intent, candidates, root / "selection.json", candidate_metadata=metadata,
                    assessments=assessments, comparison=comparison / "comparison.json", choice="4AKE",
                    chosen_assembly="1", reason="reviewed", reviewer="R")

    @unittest.skipUnless(importlib.util.find_spec("Bio"), "Biopython is required")
    def test_selection_requires_the_chosen_entity_in_the_view(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = long_fixture(root)
            first = metadata[0]
            entities = [{"entity_id": "1", "description": "Beta", "organisms": [{"name": "Homo sapiens"}],
                         "label_asym_ids": ["A"]},
                        {"entity_id": "2", "description": "Alpha", "organisms": [{"name": "Homo sapiens"}],
                         "label_asym_ids": ["B"]}]
            metadata[0] = seal_candidate_record({**first, "polymer_entities": entities,
                "assemblies": [{"assembly_id": "1", "polymer_entity_copy_counts": {"1": 1, "2": 1}}]})
            build_comparison(metadata, root / "comparison", view_options={"sources": sources})
            intent = {"molecule": "Alpha", "organism": "Homo sapiens", "mechanism": "reviewed state"}
            candidates = [{"id": r["accession"], **intent} for r in metadata]
            with self.assertRaisesRegex(ValueError, "entity|chain"):
                record_selection(intent, candidates, root / "selection.json", candidate_metadata=metadata,
                    comparison=root / "comparison" / "comparison.json", choice="4AKE",
                    chosen_assembly="1", reason="reviewed", reviewer="R")


@unittest.skipUnless(importlib.util.find_spec("Bio") and importlib.util.find_spec("numpy"),
                     "Biopython and NumPy are required")
class CoordinateProvenanceTests(unittest.TestCase):
    def make_fit(self, sources):
        chains = {a: prepare_mmcif(s["coordinate"]["path"], accession=a)["chains"]["A"]
                  for a, s in sources.items()}
        mapping = map_residues(chains["4AKE"], chains["1AKE"])
        return mapping, align_trace(chains["4AKE"], chains["1AKE"], residue_mapping=mapping)

    def test_comparison_rejects_fabricated_fit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = long_fixture(root)
            mapping, fit = self.make_fit(sources)
            fit["translation_angstrom"][0] += 10
            with self.assertRaisesRegex(ValueError, "fit|transform"):
                build_comparison(metadata, root / "bad", view_options={"sources": sources,
                    "mappings": [mapping], "fits": {"4AKE": {"reference_accession": "1AKE", "fit": fit}}})

    def test_comparison_accepts_recomputed_fit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = long_fixture(root)
            mapping, fit = self.make_fit(sources)
            result = build_comparison(metadata, root / "comparison", view_options={"sources": sources,
                "mappings": [mapping], "fits": {"4AKE": {"reference_accession": "1AKE", "fit": fit}}})
            self.assertIsNotNone(result["candidates"][0]["fit_transform"])
            self.assertTrue(result["candidates"][0]["assembly_chain_operations"]["A"][0]["identity_operation"])

    def test_fit_requires_unambiguous_identity_assembly_operation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata, sources = long_fixture(root)
            path = Path(sources["4AKE"]["coordinate"]["path"])
            path.write_text(path.read_text(encoding="utf-8").replace(
                "_pdbx_struct_assembly_gen.oper_expression 1", "_pdbx_struct_assembly_gen.oper_expression 1")
                .replace("_pdbx_struct_assembly_gen.asym_id_list A", "_pdbx_struct_assembly_gen.asym_id_list A")
                .replace("_pdbx_struct_assembly_gen.assembly_id 1\n_pdbx_struct_assembly_gen.oper_expression 1",
                         "_pdbx_struct_assembly_gen.assembly_id 1\n_pdbx_struct_assembly_gen.oper_expression '(1,2)'"),
                encoding="utf-8")
            sources["4AKE"]["coordinate"]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            mapping, fit = self.make_fit(sources)
            with self.assertRaisesRegex(ValueError, "assembly|operator|copy"):
                build_comparison(metadata, root / "bad", view_options={"sources": sources, "mappings": [mapping],
                    "fits": {"4AKE": {"reference_accession": "1AKE", "fit": fit}}})

    def test_models_do_not_mix_residues_or_components(self):
        cif = MODEL_CIF.replace("_atom_site.Cartn_z\n", "_atom_site.Cartn_z\n_atom_site.pdbx_PDB_model_num\n")
        cif = cif.split("A X 1 1 10 ? ALA CA .")[0] + (
            "A X 1 1 10 ? ALA CA . 0.5 0 0 0 1\n"
            "L X 2 . 50 ? ATP P . 1.0 4 0 0 1\n"
            "A X 1 1 10 ? ALA CA . 1.0 9 0 0 2\n"
            "A X 1 3 12 ? ASP CA . 1.0 2 0 0 2\n"
            "L X 2 . 50 ? GTP P . 1.0 4 0 0 2\n")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "models.cif"
            path.write_text(cif, encoding="utf-8")
            first = prepare_mmcif(path, accession="4AKE")
            second = prepare_mmcif(path, accession="4AKE", model=2)
            self.assertEqual(first["model_id"], "1")
            self.assertEqual(first["chains"]["A"]["sequence"], "A")
            self.assertEqual(first["chains"]["A"]["residues"][0]["coordinate_angstrom"], [0, 0, 0])
            self.assertEqual([x["component_id"] for x in first["observed_components"]], ["ATP"])
            self.assertEqual(second["chains"]["A"]["sequence"], "AD")
            self.assertEqual([x["component_id"] for x in second["observed_components"]], ["GTP"])
            self.assertNotEqual(first["chains"]["A"]["chain_instance_id"], second["chains"]["A"]["chain_instance_id"])
            with self.assertRaises(ValueError):
                prepare_mmcif(path, accession="4AKE", model=3)


if __name__ == "__main__":
    unittest.main()
