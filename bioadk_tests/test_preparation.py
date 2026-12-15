import hashlib
import math
import tempfile
import unittest
from pathlib import Path

from bioadk import preparation


def atom(serial, residue, xyz, chain="A", insertion=" "):
    x, y, z = xyz
    return (f"ATOM  {serial:5d}  CA  ALA {chain}{residue:4d}{insertion}   "
            f"{x:8.3f}{y:8.3f}{z:8.3f}{1.:6.2f}{0.:6.2f}           C\n")


def model(number, coords, residues=(1, 2, 3)):
    return f"MODEL     {number:4d}\n" + "".join(
        atom(i, r, xyz) for i, (r, xyz) in enumerate(zip(residues, coords), 1)
    ) + "ENDMDL\n"


FIRST = [(0., 0., 0.), (3.8, 0., 0.), (7.6, 0., 0.)]
SECOND = [(0., 0., 0.), (3.8, 0.3, 0.), (7.6, 0.3, 0.)]


class PreparationTests(unittest.TestCase):
    def test_prepares_selected_mapped_frames_and_preserves_input(self):
        prepare = getattr(preparation, "prepare_transition", None)
        self.assertTrue(callable(prepare), "transition preparation must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "path.pdb"
            data = (model(1, FIRST) + model(2, SECOND) + "END\n").encode()
            source.write_bytes(data)
            result = prepare(source, chain="A")
            self.assertEqual(source.read_bytes(), data)
            self.assertEqual(result["source_sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(result["units"], "angstrom")
            self.assertEqual(result["chain"], "A")
            self.assertEqual([x["residue"] for x in result["residues"]], [1, 2, 3])
            self.assertEqual(result["model_numbers"], [1, 2])
            self.assertEqual(result["coordinates"][1][1], [3.8, 0.3, 0.0])
            self.assertAlmostEqual(result["diagnostics"]["max_adjacent_displacement_angstrom"], 0.3)
            self.assertEqual(result["evidence"], "modeled")
            self.assertIsNone(result["physical_times"])

    def test_rejects_missing_chain_wrong_order_nonfinite_and_wrong_scale(self):
        prepare = getattr(preparation, "prepare_transition", None)
        self.assertTrue(callable(prepare), "transition preparation must be implemented")
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "path.pdb"
            cases = [
                (model(1, FIRST) + model(2, SECOND), "B"),
                (model(1, FIRST) + model(2, SECOND, residues=(2, 1, 3)), "A"),
                (model(1, FIRST) + model(2, [(math.nan, 0, 0), *SECOND[1:]]), "A"),
                (model(1, [(x / 10, y, z) for x, y, z in FIRST]), "A"),
            ]
            for text, chain in cases:
                source.write_text(text, encoding="ascii")
                with self.subTest(chain=chain, text=text), self.assertRaises(ValueError):
                    prepare(source, chain=chain)

            duplicate = model(1, FIRST, residues=(1, 1, 2)).splitlines(keepends=True)
            duplicate[2] = duplicate[2].replace("ALA", "GLY")
            second = model(2, SECOND, residues=(1, 1, 2)).splitlines(keepends=True)
            second[2] = second[2].replace("ALA", "GLY")
            source.write_text("".join(duplicate + second), encoding="ascii")
            with self.assertRaises(ValueError):
                prepare(source, chain="A")


if __name__ == "__main__":
    unittest.main()
