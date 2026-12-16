import unittest

from bioadk.pdb_ids import normalize_pdb_id, cif_identity


class PdbIdTests(unittest.TestCase):
    def test_legacy_and_extended_alias(self):
        legacy = normalize_pdb_id("4AKE")
        extended = normalize_pdb_id("pdb_00004ake")
        self.assertEqual(legacy.canonical, extended.canonical)
        self.assertEqual(legacy.canonical, "pdb_00004ake")
        self.assertEqual(extended.legacy, "4AKE")
        self.assertEqual(legacy.original, "4AKE")

    def test_extended_only_has_no_legacy_alias(self):
        identifier = normalize_pdb_id("PDB_1000ABCD")
        self.assertEqual(identifier.canonical, "pdb_1000abcd")
        self.assertIsNone(identifier.legacy)

    def test_invalid_identifiers(self):
        for value in ("", "4AK", "ABCD", "4AK!", "pdb_0004ake",
                      "pdb_00004ake!", "pdb__00004ake", "../4AKE", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_pdb_id(value)

    def test_cif_identity_and_generated_assembly(self):
        ordinary = b"data_4AKE\n_entry.id 4AKE\n_atom_site.Cartn_x\n"
        self.assertEqual(cif_identity(ordinary, "pdb_00004ake")["status"], "verified")
        generated = b"data_XXXX\n_struct.title 'generated'\n_atom_site.Cartn_x\n"
        self.assertEqual(cif_identity(generated, "4AKE", assembly=True)["status"], "provenance_only")
        self.assertEqual(cif_identity(generated, "4AKE")["status"], "rejected")
        mismatch = b"data_4AKE\n_entry.id 9XYZ\n_atom_site.Cartn_x\n"
        self.assertEqual(cif_identity(mismatch, "4AKE", assembly=True)["status"], "rejected")
        self.assertEqual(cif_identity(b"<html>bad</html>", "4AKE")["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
