import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bioadk.rcsb import RCSBClient
from bioadk.sequence_coordinates import fetch_sequence_alignment


class SequenceCoordinatesTests(unittest.TestCase):
    def test_snapshot_reuse_and_identity(self):
        response = {"data": {"alignments": {"query_sequence": "ACDE", "alignment_length": 4,
            "target_alignments": [{"target_id": "P00001", "orientation": None,
                "aligned_regions": [{"query_begin": 1, "query_end": 4, "target_begin": 2, "target_end": 5}]}]}}}
        with tempfile.TemporaryDirectory() as temp:
            client = RCSBClient(temp)
            with patch.object(client, "_request", return_value=json.dumps(response).encode()) as request:
                record = fetch_sequence_alignment(client, "pdb_00004ake", "1")
            body = json.loads(request.call_args.kwargs["body"])
            self.assertEqual(body["variables"]["queryId"], "4AKE_1")
            self.assertEqual(body["variables"]["to"], "UNIPROT")
            with patch.object(client, "_request", side_effect=AssertionError("network used")):
                self.assertEqual(record, fetch_sequence_alignment(client, "4AKE", "1", offline=True))
            raw = Path(temp) / record["provenance"]["raw_relative_path"]
            raw.write_bytes(b"corrupt")
            with self.assertRaises(RuntimeError):
                fetch_sequence_alignment(client, "4AKE", "1", offline=True)

    def test_graphql_error_and_extended_only_are_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            client = RCSBClient(temp)
            with patch.object(client, "_request", return_value=b'{"errors":[{"message":"failed"}]}'):
                with self.assertRaises(RuntimeError):
                    fetch_sequence_alignment(client, "4AKE", "1")
            with self.assertRaises(ValueError):
                fetch_sequence_alignment(client, "pdb_1000abcd", "1")


if __name__ == "__main__":
    unittest.main()
