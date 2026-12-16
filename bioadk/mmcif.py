"""Deterministic coarse backbone extraction from PDBx/mmCIF coordinates.

This adapter is intentionally a preparation helper, not a full structural
assessment. It retains label chain/entity IDs and never edits source files.
Biopython is imported only when the function is called so the core package
remains usable in Blender's embedded Python.
"""

import hashlib
import math
from pathlib import Path

from .pdb_ids import cif_identity, normalize_pdb_id


_AA3 = {
    "ALA":"A", "ARG":"R", "ASN":"N", "ASP":"D", "CYS":"C", "GLN":"Q",
    "GLU":"E", "GLY":"G", "HIS":"H", "ILE":"I", "LEU":"L", "LYS":"K",
    "MET":"M", "PHE":"F", "PRO":"P", "SER":"S", "THR":"T", "TRP":"W",
    "TYR":"Y", "VAL":"V", "MSE":"M", "SEC":"U", "PYL":"O",
}
_RNA3 = {"A":"A", "C":"C", "G":"G", "U":"U", "DA":"A", "DC":"C",
         "DG":"G", "DT":"T", "DI":"I", "DU":"U"}


def _column(data, key, *, required=False):
    value = data.get(key)
    if value is None:
        if required:
            raise ValueError(f"mmCIF is missing required category {key}")
        return []
    return value if isinstance(value, list) else [value]


def _sequence_letter(component, polymer_type):
    name = component.upper()
    if "polypeptide" in polymer_type:
        return _AA3.get(name, "X")
    return _RNA3.get(name, "N")


def prepare_mmcif(source, *, accession, assembly=None, include_chains=None):
    """Extract one representative backbone atom per observed polymer residue.

    Protein chains use C-alpha. DNA/RNA chains use phosphate, falling back to
    C4' where a phosphate is absent. Alternate locations are resolved by
    highest occupancy, then blank/A altloc, then lexical order. This coarse
    trace is suitable for scene blocking and review imagery, not atomistic
    chemistry, clash analysis, or complete validation.
    """
    path = Path(source).resolve()
    if not path.is_file():
        raise ValueError(f"coordinate source does not exist: {path}")
    data_bytes = path.read_bytes()
    accession = normalize_pdb_id(accession).accession
    identity = cif_identity(data_bytes, accession, assembly=assembly is not None)
    if identity["status"] == "rejected":
        raise ValueError("coordinate file identity does not match the requested PDB entry")
    try:
        from Bio.PDB.MMCIF2Dict import MMCIF2Dict
    except ImportError as exc:
        raise RuntimeError("prepare_mmcif requires Biopython in the scientific Python environment") from exc
    cif = MMCIF2Dict(str(path))
    lower_keys = {key.lower():key for key in cif}
    def values(key):
        actual = lower_keys.get(key.lower(),key)
        return [v for v in _column(cif,actual) if v not in {".","?"}]
    organisms = sorted(set(values("_entity_src_gen.pdbx_gene_src_scientific_name")
        + values("_entity_src_nat.pdbx_organism_scientific")
        + values("_pdbx_entity_src_syn.organism_scientific")))
    metadata = {"title":values("_struct.title"),"methods":values("_exptl.method"),
        "organisms":organisms,"resolution_angstrom":values("_refine.ls_d_res_high")
            + values("_em_3d_reconstruction.resolution"),
        "citation_title":values("_citation.title")[:1],
        "citation_doi":values("_citation.pdbx_database_id_DOI")[:1]}

    entity_ids = _column(cif, "_entity.id")
    descriptions = _column(cif, "_entity.pdbx_description")
    entity_kinds = _column(cif, "_entity.type")
    entity_descriptions = {str(entity): str(descriptions[i]) if i < len(descriptions) else ""
                           for i, entity in enumerate(entity_ids)}
    entity_kinds = {str(entity): str(entity_kinds[i]).lower() for i, entity in enumerate(entity_ids)
                    if i < len(entity_kinds)}
    polymer_entities = _column(cif, "_entity_poly.entity_id")
    polymer_types = _column(cif, "_entity_poly.type")
    entity_type = {str(entity): str(polymer_types[i]) if i < len(polymer_types) else ""
                   for i, entity in enumerate(polymer_entities)}

    columns = {
        "chain": _column(cif, "_atom_site.label_asym_id", required=True),
        "auth_chain": _column(cif, "_atom_site.auth_asym_id"),
        "entity": _column(cif, "_atom_site.label_entity_id", required=True),
        "seq": _column(cif, "_atom_site.label_seq_id", required=True),
        "auth_seq": _column(cif, "_atom_site.auth_seq_id"),
        "insertion": _column(cif, "_atom_site.pdbx_PDB_ins_code"),
        "comp": _column(cif, "_atom_site.label_comp_id", required=True),
        "atom": _column(cif, "_atom_site.label_atom_id", required=True),
        "alt": _column(cif, "_atom_site.label_alt_id"),
        "occ": _column(cif, "_atom_site.occupancy"),
        "x": _column(cif, "_atom_site.Cartn_x", required=True),
        "y": _column(cif, "_atom_site.Cartn_y", required=True),
        "z": _column(cif, "_atom_site.Cartn_z", required=True),
        "group": _column(cif, "_atom_site.group_PDB"),
        "model": _column(cif, "_atom_site.pdbx_PDB_model_num"),
    }
    lengths = {len(value) for value in columns.values() if value}
    if len(lengths) != 1:
        raise ValueError("mmCIF atom-site columns have inconsistent row counts")
    row_count = next(iter(lengths), 0)
    selected = None if include_chains is None else set(include_chains)
    if selected is not None and (not selected or any(not isinstance(x, str) or not x for x in selected)):
        raise ValueError("include_chains must be a nonempty collection of label chain IDs")

    residues, components = {}, {}
    choices = {"polypeptide": ("CA",), "polyribonucleotide": ("P", "C4'", "C4*")}
    for i in range(row_count):
        chain = str(columns["chain"][i])
        entity = str(columns["entity"][i])
        if entity_kinds.get(entity) in {"non-polymer", "branched"}:
            try:
                xyz = [float(columns[k][i]) for k in ("x", "y", "z")]
                if all(math.isfinite(x) for x in xyz):
                    component = {"component_id": str(columns["comp"][i]).upper(), "entity_id": entity,
                        "label_asym_id": chain,
                        "author_seq_id": str(columns["auth_seq"][i]) if columns["auth_seq"] else None,
                        "insertion_code": str(columns["insertion"][i]) if columns["insertion"] else None,
                        "model": str(columns["model"][i]) if columns["model"] else None}
                    components[tuple(component.values())] = component
            except (ValueError, TypeError, IndexError):
                pass
        if selected is not None and chain not in selected:
            continue
        polymer_type = entity_type.get(entity, "")
        if "polypeptide" not in polymer_type and "nucleotide" not in polymer_type:
            continue
        atom = str(columns["atom"][i]).strip()
        allowed = choices["polypeptide"] if "polypeptide" in polymer_type else choices["polyribonucleotide"]
        if atom not in allowed:
            continue
        seq = str(columns["seq"][i])
        if seq in {".", "?"}:
            continue
        try:
            xyz = [float(columns[k][i]) for k in ("x", "y", "z")]
            occ_text = str(columns["occ"][i]) if columns["occ"] else "1"
            occupancy = float(occ_text) if occ_text not in {".", "?"} else 1.0
        except (ValueError, IndexError, TypeError) as exc:
            raise ValueError(f"invalid backbone coordinate in label chain {chain}, residue {seq}") from exc
        if not all(math.isfinite(x) for x in xyz) or not math.isfinite(occupancy):
            raise ValueError(f"non-finite backbone coordinate in label chain {chain}, residue {seq}")
        comp = str(columns["comp"][i]).upper()
        alt = str(columns["alt"][i]) if columns["alt"] else "."
        rank = (-occupancy, allowed.index(atom),
                0 if alt in {".", "?", " "} else 1 if alt == "A" else 2, alt)
        key = (chain, seq)
        record = {"label_seq_id": seq, "component": comp, "atom": atom,
                  "coordinate_angstrom": xyz, "occupancy": occupancy, "altloc": alt}
        old = residues.get(key)
        if old is None or rank < old["_rank"]:
            residues[key] = {**record, "_rank": rank, "entity_id": entity,
                "polymer_type": polymer_type,
                "author_chain_id": str(columns["auth_chain"][i]) if columns["auth_chain"] else chain,
                "author_seq_id": str(columns["auth_seq"][i]) if columns["auth_seq"] else seq,
                "insertion_code": str(columns["insertion"][i]) if columns["insertion"] else "?"}

    chains = {}
    for (chain, seq), residue in residues.items():
        item = chains.setdefault(chain, {"entity_id": residue["entity_id"],
            "polymer_type": residue["polymer_type"], "description": entity_descriptions.get(residue["entity_id"], ""),
            "label_asym_id": chain, "author_asym_id": residue["author_chain_id"],
            "residues": []})
        item["residues"].append({k: residue[k] for k in
            ("label_seq_id", "author_seq_id", "insertion_code", "component", "atom",
             "coordinate_angstrom", "occupancy", "altloc")})
    for chain, item in chains.items():
        item["residues"].sort(key=lambda row: (int(row["label_seq_id"]) if row["label_seq_id"].isdigit() else 10**12,
                                               row["label_seq_id"]))
        polymer_type = item["polymer_type"]
        item["sequence"] = "".join(_sequence_letter(row["component"], polymer_type) for row in item["residues"])
        item["atom_selection"] = "CA" if "polypeptide" in polymer_type else "P or C4' fallback"
    if selected is not None and selected - set(chains):
        raise ValueError(f"selected label chain IDs have no polymer backbone coordinates: {sorted(selected - set(chains))}")
    return {"schema_version": 1, "accession": accession, "assembly": assembly,
            "coordinate_identity": identity,
            "source_path": str(path), "source_sha256": hashlib.sha256(data_bytes).hexdigest(),
            "metadata": metadata,
            "units": "angstrom", "chains": chains,
            "observed_components": list(components.values()) if entity_kinds else None,
            "limitations": ["One-point-per-residue backbone traces only; side chains, ligands, solvent and full atomic geometry are omitted.",
                "Generated biological assemblies must be bound to the source accession and retrieval URL in the accompanying manifest.",
                "This preparation does not verify sequence coverage, assembly correctness, membrane orientation, or biological compatibility."]}
