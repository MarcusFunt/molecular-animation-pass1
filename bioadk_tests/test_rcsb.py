import json
import tempfile
import threading
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bioadk import rcsb


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, content=b"", content_type="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        value = body["query"]["parameters"]["value"]
        if value == "empty":
            self.reply(204)
        elif value == "busy":
            self.reply(429)
        elif value == "malformed":
            self.reply(200, b"[]")
        else:
            rows = body["request_options"]["paginate"]["rows"]
            start = body["request_options"]["paginate"]["start"]
            data = {"total_count": 20, "result_set": [{"identifier": "4AKE", "score": 1.0}],
                    "test_page": [start, rows]}
            self.reply(200, json.dumps(data).encode())

    def do_GET(self):
        if self.path == "/entry/4AKE":
            self.reply(200, json.dumps({"rcsb_id": "4AKE", "struct": {"title": "ADENYLATE KINASE"},
                "rcsb_entry_container_identifiers": {"assembly_ids": ["1"], "polymer_entity_ids": ["1"]},
                "rcsb_primary_citation": {"title": "Experimental structure"}}).encode())
        elif self.path == "/files/4AKE.cif":
            self.reply(200, b"data_4AKE\n_atom_site.Cartn_x\n0.0\n", "chemical/x-mmcif")
        elif self.path == "/files/4AKE-assembly1.cif":
            self.reply(200, b"data_XXXX\n_struct.title 'generated assembly'\n_atom_site.Cartn_x\n0.0\n", "chemical/x-mmcif")
        elif self.path == "/files/3BAD-assembly1.cif":
            self.reply(200, b"data_XXXX\n_atom_site.Cartn_x\n0.0\n", "chemical/x-mmcif")
        elif self.path == "/files/9BAD.cif":
            self.reply(200, b"<html>not coordinates</html>", "text/html")
        elif self.path == "/files/8BAD.cif":
            self.send_response(200)
            self.send_header("Content-Length", "1000")
            self.end_headers()
            self.wfile.write(b"data_8BAD\n_atom_site.Cartn_x\n")
            self.close_connection = True
        else:
            self.reply(404)


class RCSBTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def client(self, path):
        factory = getattr(rcsb, "RCSBClient", None)
        self.assertTrue(callable(factory), "RCSB source adapter must be implemented")
        return factory(path, search_url=self.base + "/search", data_url=self.base + "/entry",
                       files_url=self.base + "/files", retry_delay=0)

    def test_paginated_search_empty_results_and_rate_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            client = self.client(temp)
            result = client.search("adenylate kinase", start=10, rows=2)
            self.assertEqual(result["candidate_ids"], ["4AKE"])
            self.assertEqual(result["query"]["request_options"]["paginate"], {"start": 10, "rows": 2})
            self.assertEqual(client.search("empty")["candidate_ids"], [])
            with self.assertRaises(RuntimeError):
                client.search("busy")
            with self.assertRaises(RuntimeError):
                client.search("malformed")
            with self.assertRaises(ValueError):
                client.search("kinase", rows=101)

    def test_cached_metadata_and_corrupt_download_are_not_silently_reused(self):
        with tempfile.TemporaryDirectory() as temp:
            client = self.client(temp)
            online = client.metadata("4ake")
            self.assertEqual(online["metadata"]["rcsb_id"], "4AKE")
            self.assertTrue(client.metadata("4AKE", offline=True)["reused"])
            metadata_cache = Path(temp, "metadata", "4AKE.json")
            metadata_cache.write_text('{"metadata": null}', encoding="utf-8")
            with self.assertRaises(RuntimeError):
                client.metadata("4AKE", offline=True)
            self.assertFalse(client.metadata("4AKE")["reused"])
            first = client.fetch("4AKE")
            self.assertTrue(Path(first["path"]).is_file())
            self.assertTrue(client.fetch("4AKE", offline=True)["reused"])
            assembly = client.fetch("4AKE", assembly="1")
            self.assertTrue(Path(assembly["path"]).is_file())
            self.assertTrue(client.fetch("4AKE", assembly="1", offline=True)["reused"])
            Path(first["path"]).write_bytes(b"corrupt")
            with self.assertRaises(RuntimeError):
                client.fetch("4AKE", offline=True)
            repaired = client.fetch("4AKE")
            self.assertFalse(repaired["reused"])
            self.assertNotEqual(first["path"], repaired["path"])
            self.assertEqual(Path(first["path"]).read_bytes(), b"corrupt")
            with self.assertRaises(RuntimeError):
                client.fetch("9BAD")
            with self.assertRaises(RuntimeError):
                client.fetch("3BAD", assembly="1")
            with self.assertRaises(RuntimeError):
                client.fetch("8BAD")
            self.assertFalse(Path(temp, "records", "8BAD.json").exists())
            self.assertEqual(list(Path(temp).rglob("*.partial")), [])

    def test_extended_alias_reuses_legacy_cache(self):
        with tempfile.TemporaryDirectory() as temp:
            client = self.client(temp)
            first = client.fetch("4AKE")
            alias = client.fetch("pdb_00004ake", offline=True)
            self.assertEqual(first["sha256"], alias["sha256"])
            self.assertEqual(first["path"], alias["path"])
            self.assertTrue(alias["reused"])

    def test_extended_only_download_preserves_identifier(self):
        with tempfile.TemporaryDirectory() as temp:
            client = self.client(temp)
            data = b"data_pdb_1000abcd\n_entry.id pdb_1000abcd\n_atom_site.Cartn_x\n"
            with patch.object(client, "_request", return_value=data) as request:
                record = client.fetch("PDB_1000ABCD")
            self.assertEqual(record["accession"], "pdb_1000abcd")
            self.assertIn("pdb_1000abcd.cif", request.call_args.args[0])
            self.assertTrue(client.fetch("pdb_1000abcd", offline=True)["reused"])


if __name__ == "__main__":
    unittest.main()
