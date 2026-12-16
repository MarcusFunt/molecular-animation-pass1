"""Prepare an explicitly modeled, multi-model PDB C-alpha path."""

import hashlib
import math
from pathlib import Path


def prepare_transition(source, *, chain):
    """Read a mapped path without modifying the source or inventing source times.

    This is deliberately limited to PDB MODEL records containing a single C-alpha
    per residue in a selected chain. It is not a general mmCIF or MD parser.
    """
    if not isinstance(chain, str) or len(chain) != 1 or not chain.strip():
        raise ValueError("chain must be one explicit, nonblank PDB chain ID")
    data = Path(source).read_bytes()
    try:
        lines = data.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        raise ValueError("modeled path is not ASCII PDB data") from exc
    frames, models, reference, current, residues, model_number = [], [], None, None, None, None
    for line in lines:
        record = line[:6].strip()
        if record == "MODEL":
            if current is not None:
                raise ValueError("MODEL opened before preceding ENDMDL")
            try:
                model_number = int(line[10:14])
            except ValueError as exc:
                raise ValueError("invalid PDB model number") from exc
            if model_number in models:
                raise ValueError("duplicate PDB model number")
            current, residues = [], []
        elif record == "ATOM" and line[21:22] == chain and line[12:16].strip() == "CA":
            if current is None:
                raise ValueError("selected atom is outside a MODEL")
            if len(line) < 54 or line[16:17] not in {" ", ""}:
                raise ValueError("truncated atom or alternate location requires explicit mapping")
            try:
                residue = {"chain": chain, "residue": int(line[22:26]),
                           "insertion_code": line[26:27].strip(),
                           "name": line[17:20].strip(), "atom": "CA"}
                xyz = [float(line[start:start + 8]) for start in (30, 38, 46)]
            except ValueError as exc:
                raise ValueError("invalid PDB residue identifier or coordinate") from exc
            if not all(math.isfinite(value) for value in xyz):
                raise ValueError("non-finite coordinate")
            if any((old["chain"], old["residue"], old["insertion_code"]) ==
                   (residue["chain"], residue["residue"], residue["insertion_code"]) for old in residues):
                raise ValueError("duplicate C-alpha residue mapping")
            residues.append(residue)
            current.append(xyz)
        elif record == "ENDMDL":
            if current is None or not current:
                raise ValueError(f"model has no selected C-alpha atoms for chain {chain}")
            if reference is not None and residues != reference:
                raise ValueError("model residue identities or ordering differ")
            reference = residues
            models.append(model_number)
            frames.append(current)
            current = None
    if current is not None:
        raise ValueError("PDB model is missing ENDMDL")
    if len(frames) < 2:
        raise ValueError("mapped transition requires at least two models with the selected chain")
    distances = []
    for frame in frames:
        for i in range(len(reference) - 1):
            a, b = reference[i], reference[i + 1]
            if b["residue"] == a["residue"] + 1 and not (a["insertion_code"] or b["insertion_code"]):
                distances.append(math.dist(frame[i], frame[i + 1]))
    if distances and (min(distances) < 2.5 or max(distances) > 4.5):
        raise ValueError("adjacent C-alpha distance outside 2.5–4.5 angstrom; check units and mapping")
    steps = [math.dist(a, b) for first, second in zip(frames, frames[1:])
             for a, b in zip(first, second)]
    return {"schema_version": 1, "source_sha256": hashlib.sha256(data).hexdigest(),
            "chain": chain, "units": "angstrom", "evidence": "modeled",
            "physical_times": None, "model_numbers": models, "residues": reference,
            "coordinates": frames,
            "diagnostics": {"frame_count": len(frames), "residue_count": len(reference),
                            "ca_neighbor_range_angstrom": [min(distances), max(distances)] if distances else None,
                            "ca_neighbor_threshold_angstrom": [2.5, 4.5],
                            "max_adjacent_displacement_angstrom": max(steps, default=0.0)},
            "limitations": ["Constrained interpolation is a modeled path, not measured dynamics or kinetics.",
                            "C-alpha screening does not establish full atomic geometry or a biological mechanism."]}
