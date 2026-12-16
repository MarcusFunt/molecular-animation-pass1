from pathlib import Path
import tempfile
import unittest

from bioadk.selection import record_selection, selection_is_current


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
