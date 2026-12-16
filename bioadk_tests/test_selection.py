from pathlib import Path
import tempfile
import unittest

from bioadk.selection import record_selection, selection_is_current
from bioadk.rcsb_metadata import seal_candidate_record
from bioadk.structure_quality import assess_candidate


class SelectionTests(unittest.TestCase):
    def test_choice_is_bound_to_intent_and_preserves_history(self):
        intent = {"molecule":"ATP synthase","organism":"human","mechanism":"rotation"}
        candidates = [{"id":"a","molecule":"ATP synthase","organism":"human","mechanism":"rotation"},
                      {"id":"b","molecule":"ATP synthase","organism":"human","mechanism":"rotation"}]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"selection.json"
            record = record_selection(intent,candidates,path,choice="a",reason="reference state",reviewer="reviewer")
            self.assertTrue(selection_is_current(record,intent,candidates))
            self.assertFalse(selection_is_current(record,dict(intent,mechanism="other"),candidates))
            with self.assertRaises(FileExistsError):
                record_selection(intent,candidates,path,choice="b",reason="other",reviewer="reviewer")
            with self.assertRaises(ValueError):
                record_selection({"molecule":"ATP synthase"},candidates,Path(temp)/"other.json",
                                 choice="a",reason="reference",reviewer="reviewer")

    def test_metadata_and_assembly_are_bound_to_selection(self):
        intent = {"molecule": "AdK", "organism": "E. coli", "mechanism": "domain motion"}
        candidates = [{"id": "4AKE", **intent}]
        evidence = seal_candidate_record({"schema_version": 1, "accession": "4AKE",
            "status": "available", "assemblies": [{"assembly_id": "1"}],
            "polymer_entities": [{"entity_id": "1", "description": "AdK", "organisms": [{"name": "E. coli"}]}],
            "provenance": {"raw_sha256": "a" * 64}})
        evidence = seal_candidate_record({**evidence,
            "assemblies": [{"assembly_id": "1", "polymer_entity_copy_counts": {"1": 1}}]})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "selection.json"
            record = record_selection(intent, candidates, path, candidate_metadata=[evidence],
                choice="4AKE", chosen_assembly="1", reason="reviewed", reviewer="R")
            self.assertEqual(record["decision"]["assembly_id"], "1")
            self.assertTrue(selection_is_current(record, intent, candidates, candidate_metadata=[evidence]))
            changed = seal_candidate_record({**evidence, "provenance": {"raw_sha256": "b" * 64}})
            self.assertFalse(selection_is_current(record, intent, candidates, candidate_metadata=[changed]))
            with self.assertRaises(ValueError):
                record_selection(intent, candidates, Path(temp) / "bad.json", candidate_metadata=[evidence],
                    choice="4AKE", chosen_assembly="2", reason="reviewed", reviewer="R")

    def test_quality_evidence_invalidates_selection(self):
        intent = {"molecule": "AdK", "organism": "E. coli", "mechanism": "domain motion"}
        candidates = [{"id": "4AKE", **intent}]
        evidence = seal_candidate_record({"schema_version": 1, "accession": "4AKE", "status": "available",
            "entry": {"methods": ["X-RAY DIFFRACTION"]},
            "polymer_entities": [{"entity_id": "1", "description": "AdK", "organisms": [{"name": "E. coli"}]}],
            "assemblies": [{"assembly_id": "1", "polymer_entity_copy_counts": {"1": 1}}]})
        first = assess_candidate(evidence, requirements={"assembly_id": "1"})
        second = assess_candidate(evidence, requirements={"assembly_id": "1", "required_chain_ids": ["A"]})
        with tempfile.TemporaryDirectory() as temp:
            record = record_selection(intent, candidates, Path(temp) / "selection.json",
                candidate_metadata=[evidence], assessments=[first], choice="4AKE", chosen_assembly="1",
                reason="reviewed", reviewer="R")
            self.assertTrue(selection_is_current(record, intent, candidates, candidate_metadata=[evidence], assessments=[first]))
            self.assertFalse(selection_is_current(record, intent, candidates, candidate_metadata=[evidence], assessments=[second]))
