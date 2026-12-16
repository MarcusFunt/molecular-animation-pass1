"""Offline end-to-end discovery with synthetic archive responses."""

import gzip
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bioadk.compare_view import build_comparison, verify_comparison
from bioadk.mmcif import prepare_mmcif
from bioadk.rcsb import RCSBClient
from bioadk.rcsb_metadata import collect_candidate_metadata
from bioadk.rcsb_query import METHOD, build_attribute_query
from bioadk.residue_mapping import map_residues
from bioadk.selection import record_selection, selection_is_current
from bioadk.sequence_coordinates import fetch_sequence_alignment
from bioadk.structure_quality import assess_candidate, fetch_validation
from bioadk_tests.discovery_fixture import fixture


def entry(accession, title="Synthetic entry"):
    return {"rcsb_id": accession, "struct": {"title": title}, "exptl": [{"method": "X-RAY DIFFRACTION"}],
        "rcsb_entry_info": {"resolution_combined": [2.2]},
        "rcsb_entry_container_identifiers": {"polymer_entity_ids": ["1"], "assembly_ids": ["1"]},
        "polymer_entities": [{"rcsb_id": accession + "_1",
            "rcsb_polymer_entity": {"pdbx_description": "Synthetic", "pdbx_number_of_molecules": 1},
            "entity_poly": {"type": "polypeptide(L)", "pdbx_seq_one_letter_code_can": "ACDE",
                            "rcsb_sample_sequence_length": 4},
            "rcsb_entity_source_organism": [{"ncbi_scientific_name": "Example organism", "ncbi_taxonomy_id": 1}],
            "rcsb_polymer_entity_container_identifiers": {"entity_id": "1", "asym_ids": ["A"],
                "auth_asym_ids": ["X"], "reference_sequence_identifiers": [
                    {"database_name": "UniProt", "database_accession": "P00001"}]}}],
        "assemblies": [{"rcsb_id": accession + "-1",
            "rcsb_assembly_info": {"polymer_entity_instance_count": 1},
            "pdbx_struct_assembly_gen": [{"asym_id_list": "A", "oper_expression": "1"}]}]}


def archive_response(url, *, body=None, **_):
    if "rcsbsearch" in url:
        response = {"total_count": 2, "result_set": [{"identifier": "4AKE"}, {"identifier": "1AKE"}]}
    elif "sequence-coordinates" in url:
        accession = json.loads(body)["variables"]["queryId"].split("_")[0]
        response = {"data": {"alignments": {"query_sequence": "ACDE", "alignment_length": 4,
            "target_alignments": [{"target_id": "P00001", "orientation": None, "aligned_regions": [
                {"query_begin": 1, "query_end": 4, "target_begin": 1, "target_end": 4}]}]}}}
    elif "graphql" in url:
        response = {"data": {"entries": [entry(a) for a in json.loads(body)["variables"]["ids"]]}}
    elif "validation_reports" in url:
        accession = "4AKE" if "4ake" in url.lower() else "1AKE"
        xml = (f'<wwPDB-validation-information><Entry pdbid="{accession}" percentilebins="all,xray" '
               'PDB-resolution="2.20" PDB-Rfree="NotAvailable" clashscore="15.26"/>'
               '</wwPDB-validation-information>')
        return gzip.compress(xml.encode(), mtime=0)
    else:
        raise AssertionError(f"unexpected fixture URL {url}")
    return json.dumps(response).encode()


@unittest.skipUnless(importlib.util.find_spec("Bio"), "Biopython is required")
class DiscoveryWorkflowTests(unittest.TestCase):
    def test_pinned_offline_discovery_to_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            _, sources = fixture(root)
            client = RCSBClient(root / "cache")
            query = build_attribute_query([{"attribute": METHOD, "operator": "exact_match", "value": "X-RAY DIFFRACTION"}])
            with patch.object(client, "_request", side_effect=archive_response):
                hits = client.search_query(query, rows=2)
                metadata = collect_candidate_metadata(client, hits["candidate_ids"])
                validations = [fetch_validation(client, a) for a in hits["candidate_ids"]]
                refs = [fetch_sequence_alignment(client, a, "1") for a in hits["candidate_ids"]]
            self.assertEqual(hits["candidate_ids"], ["4AKE", "1AKE"])
            with patch.object(client, "_request", side_effect=AssertionError("network used")):
                offline = collect_candidate_metadata(client, hits["candidate_ids"], offline=True)
                cached_validations = [fetch_validation(client, a, offline=True) for a in hits["candidate_ids"]]
                cached_refs = [fetch_sequence_alignment(client, a, "1", offline=True) for a in hits["candidate_ids"]]
                self.assertEqual(metadata, offline)
                self.assertEqual(validations, cached_validations)
                self.assertEqual(refs, cached_refs)
                prepared = {a: prepare_mmcif(sources[a]["coordinate"]["path"], accession=a,
                                             assembly="1", assembly_from_deposited=True)
                            for a in hits["candidate_ids"]}
                assessments = [assess_candidate(m, prepared[m["accession"]], v,
                    requirements={"required_chain_ids": ["A"]}) for m, v in zip(offline, cached_validations)]
                mapping_chains = {a: prepare_mmcif(sources[a]["coordinate"]["path"], accession=a)["chains"]["A"]
                                  for a in hits["candidate_ids"]}
                left, right = (mapping_chains[a] for a in hits["candidate_ids"])
                mapping = map_residues(left, right, reference_mapping={"source": cached_refs[0], "target": cached_refs[1]})
                self.assertEqual(mapping["coverage"]["observed_in_both"], 3)
                options = {"sources": sources, "mappings": [mapping]}
                first = build_comparison(offline, root / "first", view_options=options)
                second = build_comparison(offline, root / "second", view_options=options)
                self.assertEqual(first, second)
                self.assertTrue(verify_comparison(first, directory=root / "first"))
                intent = {"molecule": "Synthetic", "organism": "Example organism", "mechanism": "reviewed intent"}
                candidates = [{"id": a, **intent} for a in hits["candidate_ids"]]
                comparison = root / "first" / "comparison.json"
                decision = record_selection(intent, candidates, root / "selection.json", candidate_metadata=offline,
                    assessments=assessments, mappings=[mapping], comparison=comparison, choice="4AKE",
                    chosen_assembly="1", reason="Synthetic review", reviewer="fixture reviewer")
                args = dict(candidate_metadata=offline, assessments=assessments, comparison=comparison)
                self.assertTrue(selection_is_current(decision, intent, candidates, mappings=[mapping], **args))
                changed = map_residues(left, right)
                self.assertNotEqual(mapping["mapping_sha256"], changed["mapping_sha256"])
                self.assertFalse(selection_is_current(decision, intent, candidates, mappings=[changed], **args))
                copied = root / "first" / "structures" / (sources["4AKE"]["coordinate"]["sha256"] + ".cif")
                copied.write_bytes(b"changed")
                self.assertFalse(selection_is_current(decision, intent, candidates, mappings=[mapping], **args))


if __name__ == "__main__":
    unittest.main()
