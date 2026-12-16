"""Deterministic coarse backbone extraction from PDBx/mmCIF coordinates.

This adapter is intentionally a preparation helper, not a full structural
assessment. It retains label chain/entity IDs and never edits source files.
Biopython is imported only when the function is called so the core package
remains usable in Blender's embedded Python.
"""

import hashlib
import math
from pathlib import Path
import re

from .pdb_ids import cif_identity, normalize_pdb_id
from .contracts import canonical_hash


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


def _clean_id(value):
    return None if value is None or str(value).strip() in {"", ".", "?"} else str(value).strip()


def prepared_trace_hash(prepared):
    """Fingerprint coordinate-derived content, excluding local paths and retrieval metadata."""
    return canonical_hash({key: prepared.get(key) for key in
        ("accession", "assembly", "model_id", "coordinate_basis", "chains", "observed_components")})


def assembly_chain_operations(cif, assembly):
    """Describe each selected assembly chain's operations without guessing copies.

    Only a single, explicitly listed identity matrix is certified as identity.
    Complex expressions remain visible and are never certified as identity.
    """
    def col(key):
        return _column(cif, key)
    ids = col("_pdbx_struct_oper_list.id")
    matrix = [col(f"_pdbx_struct_oper_list.matrix[{i}][{j}]")
              for i in range(1, 4) for j in range(1, 4)]
    vector = [col(f"_pdbx_struct_oper_list.vector[{i}]") for i in range(1, 4)]
    identity_ids = set()
    if ids and all(len(column) == len(ids) for column in matrix + vector):
        expected = [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]
        for i, operator in enumerate(ids):
            try:
                values = [float(column[i]) for column in matrix + vector]
                if all(math.isfinite(v) and abs(v - e) <= 1e-6 for v, e in zip(values, expected)):
                    identity_ids.add(str(operator))
            except (TypeError, ValueError):
                continue
    assembly_ids = col("_pdbx_struct_assembly_gen.assembly_id")
    expressions = col("_pdbx_struct_assembly_gen.oper_expression")
    groups = col("_pdbx_struct_assembly_gen.asym_id_list")
    if not len(assembly_ids) == len(expressions) == len(groups):
        raise ValueError("invalid assembly generator columns")
    result = {}
    for aid, expression, group in zip(assembly_ids, expressions, groups):
        if str(aid) != str(assembly):
            continue
        expression = str(expression).strip()
        match = re.fullmatch(r"(?:([A-Za-z0-9_]+)|\(([A-Za-z0-9_]+)\))", expression)
        operator = (match.group(1) or match.group(2)) if match else None
        for chain in (part.strip() for part in str(group).split(",")):
            if chain:
                result.setdefault(chain, []).append({"expression": expression, "operator_id": operator,
                    "identity_operation": operator is not None and operator in identity_ids})
    return result


def _augment_sequences(cif, chains, *, accession, assembly, selected, model_id, model_count):
    """Retain declared polymer positions independently of observed coordinates."""
    def column(key):
        return _column(cif, key)
    def at(values, i):
        return values[i] if i < len(values) else None
    poly_ids = column("_entity_poly.entity_id")
    poly_seq = column("_entity_poly.pdbx_seq_one_letter_code_can")
    canonical = {}
    for i, entity in enumerate(poly_ids):
        seq = re.sub(r"\s+", "", str(at(poly_seq, i) or "")).upper()
        if re.fullmatch(r"[A-Z]+", seq):
            canonical[str(entity)] = seq
    seq_entities, seq_nums, seq_mons = (column("_entity_poly_seq." + k) for k in ("entity_id", "num", "mon_id"))
    entity_positions = {}
    for i, entity in enumerate(seq_entities):
        num, mon = _clean_id(at(seq_nums, i)), _clean_id(at(seq_mons, i))
        if num and num.isdigit() and int(num) > 0 and mon:
            entity_positions.setdefault(str(entity), {}).setdefault(num, set()).add(mon.upper())
    scheme_keys = ("asym_id", "seq_id", "auth_seq_num", "pdb_seq_num", "pdb_ins_code", "pdb_strand_id")
    scheme_cols = {k: column("_pdbx_poly_seq_scheme." + k) for k in scheme_keys}
    scheme = {}
    for i, chain_id in enumerate(scheme_cols["asym_id"]):
        num = _clean_id(at(scheme_cols["seq_id"], i))
        if num:
            scheme[(str(chain_id), num)] = {k: _clean_id(at(scheme_cols[k], i)) for k in scheme_keys}
    asym_ids, asym_entities = column("_struct_asym.id"), column("_struct_asym.entity_id")
    poly_types = dict(zip(map(str, poly_ids), map(str, column("_entity_poly.type"))))
    # Assembly files may retain asymmetric-unit declarations for chains absent
    # from that assembly. Only add coordinate-free chains for the asymmetric unit.
    if assembly is None:
        for chain_id, entity in zip(asym_ids, asym_entities):
            chain_id, entity = str(chain_id), str(entity)
            if entity in poly_types and (selected is None or chain_id in selected):
                chains.setdefault(chain_id, {"entity_id": entity, "polymer_type": poly_types[entity],
                    "description": "", "label_asym_id": chain_id, "author_asym_id": None, "residues": [],
                    "sequence": "", "atom_selection": "CA" if "polypeptide" in poly_types[entity] else "P or C4' fallback"})
    for chain_id, chain in chains.items():
        entity, kind = str(chain["entity_id"]), chain["polymer_type"]
        observed = {str(r["label_seq_id"]): (i, r) for i, r in enumerate(chain["residues"])}
        monomers, full = entity_positions.get(entity, {}), canonical.get(entity)
        declared = bool(monomers or full)
        labels = set(monomers) | set(observed)
        if full:
            labels.update(str(i) for i in range(1, len(full) + 1))
        positions = []
        for label in sorted(labels, key=lambda x: (int(x) if x.isdigit() else 10**12, x)):
            components = sorted(monomers.get(label, set()))
            index, residue = observed.get(label, (None, {}))
            row = scheme.get((chain_id, label), {})
            component = residue.get("component") or (components[0] if len(components) == 1 else None)
            letter = (full[int(label) - 1] if full and label.isdigit() and 1 <= int(label) <= len(full)
                      else _sequence_letter(component, kind) if component else "X")
            observed_auth = _clean_id(residue.get("author_seq_id"))
            observed_ins = _clean_id(residue.get("insertion_code"))
            scheme_auth, scheme_ins = row.get("auth_seq_num"), row.get("pdb_ins_code")
            conflict = bool(index is not None and scheme_auth is not None
                            and (observed_auth != scheme_auth or observed_ins != scheme_ins))
            positions.append({"label_seq_id": label, "author_seq_id": observed_auth if index is not None else scheme_auth,
                "insertion_code": observed_ins if index is not None else scheme_ins,
                "component": component, "components": components, "letter": letter,
                "observed": index is not None, "coordinate_index": index,
                "altloc": residue.get("altloc"), "numbering_conflict": conflict,
                "scheme_author_seq_id": scheme_auth, "scheme_insertion_code": scheme_ins,
                "pdb_seq_num": row.get("pdb_seq_num")})
        contiguous = bool(positions) and [p["label_seq_id"] for p in positions] == [str(i) for i in range(1, len(positions) + 1)]
        instance = f"{normalize_pdb_id(accession).canonical}:{assembly or 'asu'}:{chain_id}"
        if model_count > 1:
            instance += f":model-{model_id}"
        chain.update({"entry_id": accession, "assembly_id": assembly, "model_id": model_id,
            "chain_instance_id": instance,
            "sequence_positions": positions, "full_sequence": "".join(p["letter"] for p in positions) if declared and contiguous else None,
            "sequence_basis": ("entity_poly_seq" if monomers else "entity_poly_canonical" if full else "observed_only"),
            "sequence_complete": bool(declared and contiguous)})


def prepare_mmcif(source, *, accession, assembly=None, include_chains=None, model=None,
                  assembly_from_deposited=False):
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
    if assembly_from_deposited and assembly is None:
        raise ValueError("a deposited assembly view requires an assembly ID")
    identity = cif_identity(data_bytes, accession, assembly=assembly is not None and not assembly_from_deposited)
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
    if columns["model"]:
        raw_models = [_clean_id(v) for v in columns["model"]]
        if any(v is None or not v.isdigit() or int(v) < 1 for v in raw_models):
            raise ValueError("invalid or missing atom-site model identifiers")
        row_models = [str(int(v)) for v in raw_models]
        model_ids = list(dict.fromkeys(row_models))
    else:
        row_models, model_ids = ["1"] * row_count, ["1"]
    if not model_ids:
        raise ValueError("coordinate source has no models")
    if model is not None and (type(model) not in (int, str) or not str(model).isdigit() or int(model) < 1):
        raise ValueError("model must be a positive model identifier")
    model_id = str(int(model)) if model is not None else model_ids[0]
    if model_id not in model_ids:
        raise ValueError(f"model {model_id} is unavailable; available models are {model_ids}")
    assembly_members = None
    if assembly_from_deposited:
        assembly_members = set(assembly_chain_operations(cif, assembly))
        if not assembly_members or (selected is not None and not selected <= assembly_members):
            raise ValueError("selected chains are absent from the requested assembly")
        if selected is None:
            selected = {str(chain) for chain, entity in zip(_column(cif, "_struct_asym.id"),
                        _column(cif, "_struct_asym.entity_id")) if str(chain) in assembly_members
                        and any(kind in entity_type.get(str(entity), "") for kind in ("polypeptide", "nucleotide"))}

    residues, components = {}, {}
    choices = {"polypeptide": ("CA",), "polyribonucleotide": ("P", "C4'", "C4*")}
    for i in range(row_count):
        if row_models[i] != model_id:
            continue
        chain = str(columns["chain"][i])
        entity = str(columns["entity"][i])
        if assembly_members is not None and chain not in assembly_members:
            continue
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
    _augment_sequences(cif, chains, accession=accession, assembly=assembly, selected=selected,
                       model_id=model_id, model_count=len(model_ids))
    if selected is not None and selected - set(chains):
        raise ValueError(f"selected label chain IDs have no polymer backbone coordinates: {sorted(selected - set(chains))}")
    basis = ("deposited_asu_assembly_chains" if assembly_from_deposited else
             "archive_assembly" if assembly is not None else "deposited_asu")
    return {"schema_version": 1, "accession": accession, "assembly": assembly,
            "model_id": model_id, "available_model_ids": model_ids, "coordinate_basis": basis,
            "coordinate_identity": identity,
            "source_path": str(path), "source_sha256": hashlib.sha256(data_bytes).hexdigest(),
            "metadata": metadata,
            "units": "angstrom", "chains": chains,
            "observed_components": list(components.values()) if entity_kinds else None,
            "limitations": ["One-point-per-residue backbone traces only; side chains, ligands, solvent and full atomic geometry are omitted.",
                "Generated biological assemblies must be bound to the source accession and retrieval URL in the accompanying manifest.",
                "This preparation does not verify sequence coverage, assembly correctness, membrane orientation, or biological compatibility."]}
