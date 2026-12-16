"""ATP synthase subunit correspondence diagnostics use explicit chain instances."""

import unittest

from bioadk.atp_states import copy_assignment_report, stator_mappings


class AtpCopyDiagnosticsTests(unittest.TestCase):
    def test_all_stator_permutations_are_distinct(self):
        ref = {"alpha": ["A", "B", "C"], "beta": ["D", "E", "F"], "a": ["G"], "b": ["H"]}
        moving = {"alpha": ["I", "J", "K"], "beta": ["L", "M", "N"], "a": ["O"], "b": ["P"]}
        mappings = list(stator_mappings(ref, moving))
        self.assertEqual(len(mappings), 36)
        self.assertEqual(len({tuple(m) for m in mappings}), 36)
        self.assertTrue(all(dict(m)["G"] == "O" and dict(m)["H"] == "P" for m in mappings))
        self.assertTrue(all(len({v for _, v in m}) == 8 for m in mappings))

    def test_near_ties_and_chain_identity_are_reported(self):
        reference = {"A": {"entity_id": "1", "chain_instance_id": "reference:A"}}
        moving = {"B": {"entity_id": "1", "chain_instance_id": "moving:B"},
                  "C": {"entity_id": "1", "chain_instance_id": "moving:C"}}
        combos = [(2.0, [("A", "B")], None, None), (2.05, [("A", "C")], None, None),
                  (2.5, [("A", "B")], None, None)]
        result = copy_assignment_report(combos, reference, moving, tolerance_angstrom=0.1)
        self.assertEqual(result["near_best_count"], 2)
        self.assertTrue(result["ambiguous_within_tolerance"])
        self.assertEqual(result["assignments"][1]["mapping"][0]["moving"]["chain_instance_id"], "moving:C")
        self.assertAlmostEqual(result["assignments"][1]["delta_rmsd_angstrom"], 0.05)
        self.assertFalse(result["assignments"][2]["within_tolerance"])
        for invalid in (-1, float("nan"), True):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                copy_assignment_report(combos, reference, moving, tolerance_angstrom=invalid)


if __name__ == "__main__":
    unittest.main()
