import json
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bioadk.rcsb import RCSBClient
from bioadk.rcsb_query import build_attribute_query, compose_queries


ORGANISM = "rcsb_entity_source_organism.ncbi_scientific_name"
METHOD = "exptl.method"
RESOLUTION = "rcsb_entry_info.resolution_combined"
ACCESSION = "rcsb_polymer_entity_container_identifiers.reference_sequence_identifiers.database_accession"


class QueryTests(unittest.TestCase):
    def test_attribute_query_preserves_scope(self):
        query = build_attribute_query([
            {"attribute": ORGANISM, "operator": "exact_match", "value": "Homo sapiens"},
            {"attribute": METHOD, "operator": "exact_match", "value": "X-RAY DIFFRACTION"},
            {"attribute": RESOLUTION, "operator": "less_or_equal", "value": 2.5},
            {"attribute": ACCESSION, "operator": "exact_match", "value": "P00568"},
        ])
        self.assertEqual(query["logical_operator"], "and")
        self.assertEqual([x["parameters"]["attribute"] for x in query["nodes"]],
                         [ORGANISM, METHOD, RESOLUTION, ACCESSION])
        self.assertTrue(all(x["service"] == "text" for x in query["nodes"]))

    def test_boolean_queries(self):
        a = build_attribute_query([{"attribute": METHOD, "operator": "exact_match", "value": "X-RAY DIFFRACTION"}])
        b = build_attribute_query([{"attribute": ORGANISM, "operator": "exact_match", "value": "Homo sapiens"}])
        query = compose_queries([a, b], operator="or")
        self.assertEqual(query, {"type": "group", "logical_operator": "or", "nodes": [a, b]})

    def test_pagination_and_empty_results(self):
        query = build_attribute_query([{"attribute": ORGANISM, "operator": "exact_match", "value": "Homo sapiens"}])
        with tempfile.TemporaryDirectory() as temp:
            client = RCSBClient(temp)
            reply = {"total_count": 8, "result_set": [{"identifier": "4AKE_1", "score": 1.0}]}
            with patch.object(client, "_request", return_value=json.dumps(reply).encode()) as request:
                page = client.search_query(query, start=2, rows=1, return_type="polymer_entity")
            body = json.loads(request.call_args.kwargs["body"])
            self.assertEqual(body["query"], query)
            self.assertEqual(body["return_type"], "polymer_entity")
            self.assertEqual(body["request_options"]["paginate"], {"start": 2, "rows": 1})
            self.assertEqual(page["next_offset"], 3)
            self.assertEqual(page["identifier_type"], "polymer_entity")
            self.assertEqual(page["candidate_ids"], ["4AKE_1"])
            provenance = page["provenance"]
            self.assertEqual(provenance["url"], client.search_url)
            raw = (Path(temp) / provenance["raw_relative_path"]).read_bytes()
            self.assertEqual(raw, json.dumps(reply).encode())
            self.assertEqual(hashlib.sha256(raw).hexdigest(), provenance["raw_sha256"])
            with patch.object(client, "_request", return_value=b""):
                self.assertIsNone(client.search_query(query)["next_offset"])
            with patch.object(client, "_request", return_value=b"[]"), self.assertRaises(RuntimeError):
                client.search_query(query)

    def test_invalid_query_rejected(self):
        for condition in ({"attribute": "unrecognized.field", "operator": "exact_match", "value": "x"},
                          {"attribute": RESOLUTION, "operator": "contains_phrase", "value": "2"},
                          {"attribute": RESOLUTION, "operator": "less_or_equal", "value": True}):
            with self.subTest(condition=condition), self.assertRaises(ValueError):
                build_attribute_query([condition])
        with self.assertRaises(ValueError):
            compose_queries([{"type": "unknown"}], operator="and")
        with self.assertRaises(ValueError):
            compose_queries([], operator="xor")

    def test_entry_match_does_not_prove_same_entity(self):
        from bioadk.rcsb_query import matching_entities
        conditions = [{"attribute": ORGANISM, "operator": "exact_match", "value": "Homo sapiens"},
                      {"attribute": ACCESSION, "operator": "exact_match", "value": "P00568"}]
        entities = [{"entity_id": "1", "attributes": {ORGANISM: "Homo sapiens", ACCESSION: ["P00000"]}},
                    {"entity_id": "2", "attributes": {ORGANISM: "Mus musculus", ACCESSION: ["P00568"]}}]
        self.assertEqual(matching_entities(entities, conditions), [])

    def test_recheck_uses_normalized_candidate_entities(self):
        from bioadk.rcsb_query import matching_entities, recheck_candidate_entities
        from bioadk.rcsb_metadata import seal_candidate_record
        conditions = [{"attribute": ORGANISM, "operator": "exact_match", "value": "Homo sapiens"},
                      {"attribute": ACCESSION, "operator": "exact_match", "value": "P00568"}]
        entities = [{"entity_id": "1", "organisms": [{"name": "Homo sapiens", "taxonomy_id": 9606}],
                     "uniprot": ["P00000"]},
                    {"entity_id": "2", "organisms": [{"name": "Mus musculus", "taxonomy_id": 10090}],
                     "uniprot": ["P00568"]}]
        self.assertEqual(matching_entities(entities, conditions), [])
        entities[0]["uniprot"] = ["P00568"]
        self.assertEqual(matching_entities(entities, conditions), ["1"])
        record = seal_candidate_record({"schema_version": 1, "accession": "4AKE",
                                        "status": "available", "polymer_entities": entities})
        result = recheck_candidate_entities([record], conditions)[0]
        self.assertEqual(result["matching_entity_ids"], ["1"])
        self.assertEqual(result["metadata_sha256"], record["record_sha256"])
        with self.assertRaises(ValueError):
            recheck_candidate_entities([record], [{"attribute": METHOD, "operator": "exact_match",
                                                   "value": "X-RAY DIFFRACTION"}])


if __name__ == "__main__":
    unittest.main()
