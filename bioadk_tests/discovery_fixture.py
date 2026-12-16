"""Synthetic offline comparison fixtures. Coordinates have no scientific meaning."""

import hashlib
from pathlib import Path
from bioadk.rcsb_metadata import seal_candidate_record

# Synthetic coordinates exercise numbering and display only. They are not PDB data.
CIF = """data_4AKE
_entry.id 4AKE
_struct.title 'Synthetic comparison fixture'
loop_
_entity.id
_entity.type
_entity.pdbx_description
1 polymer 'Synthetic protein'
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
_struct_asym.id A
_struct_asym.entity_id 1
_pdbx_struct_assembly.id 1
_pdbx_struct_assembly_gen.assembly_id 1
_pdbx_struct_assembly_gen.oper_expression 1
_pdbx_struct_assembly_gen.asym_id_list A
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
A X 1 2 11 A CYS CA . 1.0 1 0 0
A X 1 4 13 ? GLU CA . 1.0 3 0 0
"""


def fixture(root):
    candidates, sources = [], {}
    for accession in ("4AKE", "1AKE"):
        record = seal_candidate_record({"schema_version": 1, "accession": accession, "status": "available",
            "retrieved_at": "2026-12-16T00:00:00+00:00", "entry": {"methods": ["X-RAY DIFFRACTION"]},
            "polymer_entities": [{"entity_id": "1", "label_asym_ids": ["A"],
                "description": "Synthetic", "organisms": [{"name": "Example organism"}]}],
            "assemblies": [{"assembly_id": "1", "polymer_entity_copy_counts": {"1": 1}}]})
        candidates.append(record)
        path = root / (accession + ".cif")
        path.write_text(CIF.replace("4AKE", accession), encoding="utf-8")
        sources[accession] = {"coordinate": {"accession": accession, "path": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "assembly": None,
            "url": "fixture:" + accession}, "assembly_id": "1", "chain_ids": ["A"],
            "annotations": [{"label_asym_id": "A", "label_seq_id": 2, "text": "Observed residue"}]}
    return candidates, sources


