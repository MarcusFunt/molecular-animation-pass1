import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bioadk.rcsb import RCSBClient
from bioadk.rcsb_metadata import collect_candidate_metadata, verify_candidate_record


def entry(accession="4AKE"):
    return {
        "rcsb_id": accession, "struct": {"title": "Example structure"},
        "exptl": [{"method": "X-RAY DIFFRACTION"}],
        "rcsb_entry_info": {"resolution_combined": [2.2]},
        "rcsb_accession_info": {"revision_date": "2025-01-01"},
        "rcsb_primary_citation": {"title": "Example", "pdbx_database_id_DOI": "10.example/test"},
        "rcsb_entry_container_identifiers": {"polymer_entity_ids": ["1", "2"], "assembly_ids": ["1", "2"]},
        "polymer_entities": [
            {"rcsb_id": accession + "_1", "rcsb_polymer_entity": {"pdbx_description": "Alpha", "pdbx_number_of_molecules": 2},
             "entity_poly": {"type": "polypeptide(L)", "pdbx_seq_one_letter_code_can": "ACDE"},
             "rcsb_entity_source_organism": [{"ncbi_scientific_name": "Homo sapiens", "ncbi_taxonomy_id": 9606}],
             "rcsb_polymer_entity_container_identifiers": {"entity_id": "1", "asym_ids": ["A", "B"],
                 "auth_asym_ids": ["X", "Y"], "reference_sequence_identifiers": [
                     {"database_name": "UniProt", "database_accession": "P00001"}]}},
            {"rcsb_id": accession + "_2", "rcsb_polymer_entity": {"pdbx_description": "Beta"},
             "rcsb_polymer_entity_container_identifiers": {"entity_id": "2", "asym_ids": ["C"]}}],
        "assemblies": [
            {"rcsb_id": accession + "-1", "rcsb_assembly_info": {"polymer_entity_instance_count": 5},
             "pdbx_struct_assembly_gen": [{"asym_id_list": "A,B", "oper_expression": "(1,2)"},
                                           {"asym_id_list": "C", "oper_expression": "1"}]},
            {"rcsb_id": accession + "-2", "rcsb_assembly_info": {}, "pdbx_struct_assembly_gen": []}],
        "nonpolymer_entities": None}


class MetadataTests(unittest.TestCase):
    def test_entity_and_assembly_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            client = RCSBClient(temp)
            data = json.dumps({"data": {"entries": [entry()]}}).encode()
            with patch.object(client, "_request", return_value=data) as request:
                record = collect_candidate_metadata(client, ["4AKE"])[0]
            self.assertEqual(request.call_count, 1)
            self.assertEqual(record["status"], "partial")
            self.assertEqual(record["polymer_entities"][0]["uniprot"], ["P00001"])
            self.assertEqual(record["polymer_entities"][1]["organisms"], [])
            self.assertEqual(record["assemblies"][0]["entity_copy_counts"], {"1": 4, "2": 1})
            self.assertEqual(record["assemblies"][0]["polymer_entity_copy_counts"], {"1": 4, "2": 1})
            self.assertIsNone(record["assemblies"][1]["entity_copy_counts"])
            self.assertTrue(verify_candidate_record(record))

    def test_partial_batch_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            client = RCSBClient(temp)
            response = {"data": {"entries": [entry(), None]},
                        "errors": [{"message": "unavailable", "path": ["entries", 1]}]}
            with patch.object(client, "_request", return_value=json.dumps(response).encode()):
                a, b = collect_candidate_metadata(client, ["4AKE", "1AKE"])
            self.assertNotEqual(a["status"], "unavailable")
            self.assertEqual(b["status"], "unavailable")
            self.assertTrue(b["errors"])

    def test_foreign_entity_is_not_attributed_to_entry(self):
        wrong = entry()
        wrong["polymer_entities"][0]["rcsb_id"] = "1AKE_1"
        with tempfile.TemporaryDirectory() as temp:
            client = RCSBClient(temp)
            with patch.object(client, "_request", return_value=json.dumps({"data": {"entries": [wrong]}}).encode()):
                record = collect_candidate_metadata(client, ["4AKE"])[0]
            self.assertEqual([p["entity_id"] for p in record["polymer_entities"]], ["2"])
            self.assertIn("mismatched polymer entity identity", record["unavailable_fields"])

    def test_offline_snapshot_reuse(self):
        with tempfile.TemporaryDirectory() as temp:
            client = RCSBClient(temp)
            raw = json.dumps({"data": {"entries": [entry()]}}).encode()
            with patch.object(client, "_request", return_value=raw) as request:
                first, alias = collect_candidate_metadata(client, ["4AKE", "pdb_00004ake"])
                self.assertEqual(request.call_count, 1)
            with patch.object(client, "_request", side_effect=AssertionError("network used")):
                cached, missing = collect_candidate_metadata(client, ["4AKE", "1AKE"], offline=True)
            self.assertEqual(first, alias)
            self.assertEqual(first, cached)
            self.assertEqual(missing["status"], "unavailable")
            changed = copy.deepcopy(entry())
            changed["struct"]["title"] = "Updated"
            with patch.object(client, "_request", return_value=json.dumps({"data": {"entries": [changed]}}).encode()):
                refreshed = collect_candidate_metadata(client, ["4AKE"])[0]
            self.assertNotEqual(first["record_sha256"], refreshed["record_sha256"])
            self.assertTrue((Path(temp) / "candidates" / "records" / (first["record_sha256"] + ".json")).is_file())
            self.assertTrue((Path(temp) / first["provenance"]["raw_relative_path"]).is_file())
            (Path(temp) / first["provenance"]["raw_relative_path"]).write_bytes(b"corrupt")
            self.assertFalse(verify_candidate_record(first, cache_dir=temp))


if __name__ == "__main__":
    unittest.main()
