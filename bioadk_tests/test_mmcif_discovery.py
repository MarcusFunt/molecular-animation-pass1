import importlib.util
from pathlib import Path
import tempfile
import unittest

from bioadk.mmcif import prepare_mmcif


CIF = """data_4AKE
_entry.id 4AKE
_struct.title 'Synthetic mapping fixture'
loop_
_entity.id
_entity.type
_entity.pdbx_description
1 polymer 'Example polymer'
2 non-polymer ATP
_entity_poly.entity_id 1
_entity_poly.type 'polypeptide(L)'
_entity_poly.pdbx_seq_one_letter_code_can ACDE
loop_
_entity_poly_seq.entity_id
_entity_poly_seq.num
_entity_poly_seq.mon_id
1 1 ALA
1 2 CYS
1 3 ASP
1 4 GLU
loop_
_struct_asym.id
_struct_asym.entity_id
A 1
L 2
loop_
_pdbx_poly_seq_scheme.asym_id
_pdbx_poly_seq_scheme.seq_id
_pdbx_poly_seq_scheme.auth_seq_num
_pdbx_poly_seq_scheme.pdb_ins_code
_pdbx_poly_seq_scheme.pdb_strand_id
A 1 10 ? X
A 2 11 A X
A 3 12 ? X
A 4 13 ? X
loop_
_atom_site.label_asym_id
_atom_site.auth_asym_id
_atom_site.label_entity_id
_atom_site.label_seq_id
_atom_site.auth_seq_id
_atom_site.pdbx_PDB_ins_code
_atom_site.label_comp_id
_atom_site.label_atom_id
_atom_site.label_alt_id
_atom_site.occupancy
_atom_site.Cartn_x
_atom_site.Cartn_y
_atom_site.Cartn_z
A X 1 1 10 ? ALA CA . 1.0 0 0 0
A X 1 2 11 A CYS CA A 0.6 1 0 0
A X 1 2 11 A CYS CA B 0.4 2 0 0
A X 1 4 13 ? GLU CA . 1.0 3 0 0
L X 2 . 50 ? ATP P . 1.0 4 0 0
"""


@unittest.skipUnless(importlib.util.find_spec("Bio"), "Biopython is required")
class MmcifDiscoveryTests(unittest.TestCase):
    def test_declared_sequence_numbering_and_components(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.cif"
            path.write_text(CIF, encoding="utf-8")
            prepared = prepare_mmcif(path, accession="4AKE", assembly="1")
        chain = prepared["chains"]["A"]
        self.assertEqual(chain["full_sequence"], "ACDE")
        self.assertEqual(chain["sequence"], "ACE")
        self.assertEqual(chain["sequence_positions"][1]["insertion_code"], "A")
        self.assertEqual(chain["sequence_positions"][1]["altloc"], "A")
        self.assertFalse(chain["sequence_positions"][2]["observed"])
        self.assertEqual(chain["sequence_positions"][2]["author_seq_id"], "12")
        self.assertEqual(prepared["observed_components"][0]["component_id"], "ATP")
        self.assertEqual(chain["chain_instance_id"], "pdb_00004ake:1:A")


if __name__ == "__main__":
    unittest.main()
