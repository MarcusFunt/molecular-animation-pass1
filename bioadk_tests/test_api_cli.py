import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bioadk import api
from test_contracts import ASSET


class AgentInterfaceTests(unittest.TestCase):
    def test_python_and_cli_validate_the_same_record_and_diagnostics(self):
        validate_file = getattr(api, "validate_file", None)
        self.assertTrue(callable(validate_file), "structured validation must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "asset.json")
            path.write_text(json.dumps(ASSET), encoding="utf-8")
            expected = validate_file("asset", path)
            result = subprocess.run([sys.executable, "-m", "bioadk", "validate", "asset", str(path)],
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), expected)
            bad = dict(ASSET, units="unknown")
            path.write_text(json.dumps(bad), encoding="utf-8")
            result = subprocess.run([sys.executable, "-m", "bioadk", "validate", "asset", str(path)],
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)["status"], "error")

    def test_ambiguous_intent_requires_selection_and_stable_candidates(self):
        select = getattr(api, "select_candidates", None)
        self.assertTrue(callable(select), "candidate selection must be implemented")
        candidates = [{"id": "pdb:7PMD", "molecule": "myosin V", "organism": "mouse", "mechanism": "processive walking"},
                      {"id": "pdb:4ZG4", "molecule": "myosin V", "organism": "human", "mechanism": "ensemble transport"}]
        ambiguous = select({"molecule": "myosin V"}, candidates)
        self.assertEqual(ambiguous["status"], "selection_needed")
        self.assertEqual([x["id"] for x in ambiguous["candidates"]], ["pdb:4ZG4", "pdb:7PMD"])
        self.assertTrue(ambiguous["reasons"])
        selected = select({"molecule": "myosin V", "organism": "mouse",
                           "mechanism": "processive walking"}, list(reversed(candidates)))
        self.assertEqual(selected["status"], "selected")
        self.assertEqual(selected["selected_id"], "pdb:7PMD")


if __name__ == "__main__":
    unittest.main()
