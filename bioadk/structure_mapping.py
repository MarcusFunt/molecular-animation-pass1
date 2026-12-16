"""Sequence-guided rigid fitting for explicitly reviewed structural mappings.

The calculations are useful for preparation and diagnostics. A fit alone does
not establish that two chains represent a biological transition.
"""

import math

from .contracts import canonical_hash


def _mapped_pairs(source_chain, target_chain, mapping):
    body = {k: v for k, v in mapping.items() if k != "mapping_sha256"}
    if (canonical_hash(body) != mapping.get("mapping_sha256") or mapping.get("status") != "mapped"
            or mapping.get("source_chain_sha256") != canonical_hash(source_chain)
            or mapping.get("target_chain_sha256") != canonical_hash(target_chain)):
        raise ValueError("residue mapping is invalid, ambiguous, or stale for these chains")
    pairs, info, excluded = [], {}, []
    seen_s, seen_t = set(), set()
    for pair in mapping["pairs"]:
        s, t = pair["source"], pair["target"]
        if not s.get("observed") or not t.get("observed"):
            excluded.append({"source_label_seq_id": s["label_seq_id"], "target_label_seq_id": t["label_seq_id"],
                             "reason": "missing_coordinates"})
            continue
        si, ti = s.get("coordinate_index"), t.get("coordinate_index")
        if (type(si) is not int or type(ti) is not int or not 0 <= si < len(source_chain["residues"])
                or not 0 <= ti < len(target_chain["residues"]) or si in seen_s or ti in seen_t
                or str(source_chain["residues"][si]["label_seq_id"]) != s["label_seq_id"]
                or str(target_chain["residues"][ti]["label_seq_id"]) != t["label_seq_id"]):
            raise ValueError("residue mapping contains inconsistent coordinate indices")
        seen_s.add(si)
        seen_t.add(ti)
        pairs.append((si, ti))
        info[(si, ti)] = pair
    return pairs, info, excluded


def align_trace(source_chain, target_chain, *, source_limit=None, target_limit=None,
                outlier_cutoff_angstrom=5.0, residue_mapping=None):
    """Fit source trace onto target after sequence alignment; return row-vector transform."""
    for limit in (source_limit, target_limit):
        if limit is not None and (type(limit) is not int or limit < 1):
            raise ValueError("fit limits must be positive integers")
    if (type(outlier_cutoff_angstrom) not in (int, float) or not math.isfinite(outlier_cutoff_angstrom)
            or outlier_cutoff_angstrom <= 0):
        raise ValueError("fit outlier cutoff must be finite and positive")
    try:
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("structure alignment requires NumPy") from exc
    source_sequence, target_sequence = source_chain.get("sequence", ""), target_chain.get("sequence", "")
    if not source_sequence or not target_sequence:
        raise ValueError("both chains require an observed sequence")
    if residue_mapping is None:
        pairs, pair_info, excluded = sequence_pairs(source_chain, target_chain), {}, []
    else:
        pairs, pair_info, excluded = _mapped_pairs(source_chain, target_chain, residue_mapping)
    residues_s, residues_t = source_chain["residues"], target_chain["residues"]
    allowed = []
    for s, t in pairs:
        if (source_limit is None or s < source_limit) and (target_limit is None or t < target_limit):
            allowed.append((s, t))
        elif residue_mapping is not None:
            excluded.append({"source_label_seq_id": residues_s[s]["label_seq_id"],
                             "target_label_seq_id": residues_t[t]["label_seq_id"], "reason": "outside_limits"})
    pairs = allowed
    if len(pairs) < 20:
        raise ValueError(f"only {len(pairs)} sequence-aligned backbone atoms are available for fitting")
    source_points = np.asarray([residues_s[s]["coordinate_angstrom"] for s, _ in pairs], dtype=float)
    target_points = np.asarray([residues_t[t]["coordinate_angstrom"] for _, t in pairs], dtype=float)
    if source_points.shape != target_points.shape or not np.isfinite(source_points).all() or not np.isfinite(target_points).all():
        raise ValueError("alignment coordinate pairs are invalid")
    keep = np.ones(len(pairs), dtype=bool)
    rotation, translation = None, None
    for _ in range(8):
        if int(keep.sum()) < 20:
            break
        a, b = source_points[keep], target_points[keep]
        ca, cb = a.mean(axis=0), b.mean(axis=0)
        u, _, vh = np.linalg.svd((a - ca).T @ (b - cb))
        correction = np.eye(3)
        correction[2, 2] = 1.0 if np.linalg.det(u @ vh) >= 0 else -1.0
        rotation = u @ correction @ vh
        translation = cb - ca @ rotation
        residuals = np.linalg.norm(source_points @ rotation + translation - target_points, axis=1)
        updated = residuals <= outlier_cutoff_angstrom
        if np.array_equal(updated, keep):
            break
        keep = updated
    if rotation is None or int(keep.sum()) < 20:
        raise ValueError("rigid fit retained fewer than 20 aligned backbone atoms")
    residuals = np.linalg.norm(source_points @ rotation + translation - target_points, axis=1)
    retained = residuals[keep]
    identity_fraction = (sum(pair_info[(s, t)]["same_residue"] for s, t in pairs) / len(pairs)
                         if residue_mapping is not None else
                         sum(source_sequence[s] == target_sequence[t] for s, t in pairs) / len(pairs))
    result = {"rotation_row_vector": rotation.tolist(), "translation_angstrom": translation.tolist(),
            "fit": {"sequence_alignment_pairs": len(pairs), "retained_pairs": int(keep.sum()),
                    "identity_fraction": identity_fraction,
                    "rmsd_angstrom": float(math.sqrt(float(np.mean(retained ** 2)))),
                    "max_retained_residual_angstrom": float(retained.max()),
                    "outlier_cutoff_angstrom": float(outlier_cutoff_angstrom)},
            "limitations": ["Sequence-guided least-squares rigid fitting; no domain-specific mapping was inferred.",
                "Rigid-fit quality and sequence identity do not establish state compatibility or mechanism."]}
    if residue_mapping is not None:
        details = []
        for i, (s, t) in enumerate(pairs):
            row = {"source_label_seq_id": residues_s[s]["label_seq_id"],
                   "target_label_seq_id": residues_t[t]["label_seq_id"],
                   "residual_angstrom": float(residuals[i]), "retained": bool(keep[i])}
            details.append(row)
            if not keep[i]:
                excluded.append({**row, "reason": "fit_outlier"})
        result.update({"mapping_sha256": residue_mapping["mapping_sha256"],
                       "fit_parameters": {"source_limit": source_limit, "target_limit": target_limit,
                                          "outlier_cutoff_angstrom": outlier_cutoff_angstrom},
                       "pair_residuals": details, "excluded_pairs": excluded})
    return result


def _aligner(polymer_type):
    try:
        from Bio.Align import PairwiseAligner, substitution_matrices
    except ImportError as exc:
        raise RuntimeError("sequence alignment requires Biopython") from exc
    aligner = PairwiseAligner()
    aligner.mode = "global"
    if "nucleotide" in polymer_type:
        aligner.match_score, aligner.mismatch_score = 2.0, -1.0
        aligner.open_gap_score, aligner.extend_gap_score = -6.0, -0.5
    else:
        aligner.substitution_matrix = substitution_matrices.load("BLOSUM62")
        aligner.open_gap_score, aligner.extend_gap_score = -10.0, -0.5
    return aligner


def sequence_pairs(source_chain, target_chain):
    """Return aligned trace-residue indices in source/target order."""
    source_sequence, target_sequence = source_chain.get("sequence", ""), target_chain.get("sequence", "")
    if not source_sequence or not target_sequence:
        raise ValueError("both chains require an observed sequence")
    aligner = _aligner(source_chain.get("polymer_type", ""))
    indices = aligner.align(source_sequence, target_sequence)[0].indices
    return [(int(s), int(t)) for s, t in zip(indices[0], indices[1]) if s >= 0 and t >= 0]


def alignment_index_options(source, target, *, polymer_type=""):
    """Return up to two optimal sequence alignments to expose ambiguity."""
    if not source or not target or len(source) * len(target) > 4_000_000:
        raise ValueError("sequence alignment requires nonempty sequences within the local size limit")
    aligner = _aligner(polymer_type)
    if "nucleotide" not in polymer_type:
        alphabet = set(aligner.substitution_matrix.alphabet)
        source = "".join(c if c in alphabet else "X" for c in source)
        target = "".join(c if c in alphabet else "X" for c in target)
    options = []
    for alignment in aligner.align(source, target):
        indices = alignment.indices
        pairs = [(int(s), int(t)) for s, t in zip(indices[0], indices[1]) if s >= 0 and t >= 0]
        if pairs not in options:
            options.append(pairs)
        if len(options) == 2:
            break
    return options


def map_trace_states(reference_chain, moving_chain, *, stable_residue_limit=None, residue_mapping=None):
    """Fit moving onto a stable reference core, then return a common residue map."""
    fit = align_trace(moving_chain, reference_chain, source_limit=stable_residue_limit,
                      target_limit=stable_residue_limit, residue_mapping=residue_mapping)
    pairs = (sequence_pairs(moving_chain, reference_chain) if residue_mapping is None
             else _mapped_pairs(moving_chain, reference_chain, residue_mapping)[0])
    reference_residues = reference_chain["residues"]
    moving_residues = moving_chain["residues"]
    reference_coordinates, moving_coordinates, mapping = [], [], []
    for moving_index, reference_index in pairs:
        moving = moving_residues[moving_index]["coordinate_angstrom"]
        reference = reference_residues[reference_index]["coordinate_angstrom"]
        transformed = transform_point(moving, fit)
        reference_coordinates.append(reference)
        moving_coordinates.append(transformed)
        mapping.append({"moving_label_seq_id": moving_residues[moving_index]["label_seq_id"],
            "reference_label_seq_id": reference_residues[reference_index]["label_seq_id"],
            "component": reference_residues[reference_index]["component"]})
    if len(mapping) < 20:
        raise ValueError("common state mapping contains fewer than 20 residues")
    geometry = []
    for amount in (0.0, 0.25, 0.5, 0.75, 1.0):
        coords = [[moving_coordinates[i][k] * (1 - amount) + reference_coordinates[i][k] * amount
                   for k in range(3)] for i in range(len(mapping))]
        distances = []
        for i, (moving_index, reference_index) in enumerate(pairs[:-1]):
            next_moving, next_reference = pairs[i + 1]
            m0, m1 = moving_residues[moving_index], moving_residues[next_moving]
            r0, r1 = reference_residues[reference_index], reference_residues[next_reference]
            if (int(m1["label_seq_id"]) == int(m0["label_seq_id"]) + 1
                    and int(r1["label_seq_id"]) == int(r0["label_seq_id"]) + 1):
                p, q = coords[i], coords[i + 1]
                distances.append(math.dist(p, q))
        geometry.append({"blend_fraction": amount, "ca_or_backbone_neighbor_range_angstrom":
            [min(distances), max(distances)] if distances else None,
            "out_of_screen_range_count": sum(distance < 2.5 or distance > 4.5 for distance in distances)})
    return {"fit": fit, "mapping": mapping, "moving_coordinates_angstrom": moving_coordinates,
            "reference_coordinates_angstrom": reference_coordinates, "geometry_screen": geometry,
            "limitations": ["Endpoint states were sequence-aligned and rigidly superposed on the declared stable-core residue range.",
                "Intermediate shape-key positions are linear display interpolation and are not an observed trajectory."]}


def transform_point(point, fit):
    """Apply an align_trace row-vector rotation and translation to one 3D point."""
    rotation, translation = fit["rotation_row_vector"], fit["translation_angstrom"]
    return [sum(float(point[i]) * float(rotation[i][j]) for i in range(3)) + float(translation[j])
            for j in range(3)]


def transform_chain(chain, fit):
    return {**chain, "residues": [{**residue,
        "coordinate_angstrom": transform_point(residue["coordinate_angstrom"], fit)}
        for residue in chain["residues"]]}
