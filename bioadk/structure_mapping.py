"""Sequence-guided rigid fitting for explicitly reviewed structural mappings.

The calculations are useful for preparation and diagnostics. A fit alone does
not establish that two chains represent a biological transition.
"""

import math


def align_trace(source_chain, target_chain, *, source_limit=None, target_limit=None,
                outlier_cutoff_angstrom=5.0):
    """Fit source trace onto target after sequence alignment; return row-vector transform."""
    try:
        import numpy as np
        from Bio.Align import PairwiseAligner, substitution_matrices
    except ImportError as exc:
        raise RuntimeError("structure alignment requires NumPy and Biopython") from exc
    source_sequence, target_sequence = source_chain.get("sequence", ""), target_chain.get("sequence", "")
    if not source_sequence or not target_sequence:
        raise ValueError("both chains require an observed sequence")
    pairs = sequence_pairs(source_chain, target_chain)
    residues_s, residues_t = source_chain["residues"], target_chain["residues"]
    pairs = [(s, t) for s, t in pairs if (source_limit is None or s < source_limit)
             and (target_limit is None or t < target_limit)]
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
    return {"rotation_row_vector": rotation.tolist(), "translation_angstrom": translation.tolist(),
            "fit": {"sequence_alignment_pairs": len(pairs), "retained_pairs": int(keep.sum()),
                    "identity_fraction": sum(source_sequence[s] == target_sequence[t] for s, t in pairs) / len(pairs),
                    "rmsd_angstrom": float(math.sqrt(float(np.mean(retained ** 2)))),
                    "max_retained_residual_angstrom": float(retained.max()),
                    "outlier_cutoff_angstrom": float(outlier_cutoff_angstrom)},
            "limitations": ["Sequence-guided least-squares rigid fitting; no domain-specific mapping was inferred.",
                "Rigid-fit quality and sequence identity do not establish state compatibility or mechanism."]}


def sequence_pairs(source_chain, target_chain):
    """Return aligned trace-residue indices in source/target order."""
    try:
        from Bio.Align import PairwiseAligner, substitution_matrices
    except ImportError as exc:
        raise RuntimeError("sequence alignment requires Biopython") from exc
    source_sequence, target_sequence = source_chain.get("sequence", ""), target_chain.get("sequence", "")
    if not source_sequence or not target_sequence:
        raise ValueError("both chains require an observed sequence")
    aligner = PairwiseAligner()
    aligner.mode = "global"
    if "nucleotide" in source_chain.get("polymer_type", ""):
        aligner.match_score, aligner.mismatch_score = 2.0, -1.0
        aligner.open_gap_score, aligner.extend_gap_score = -6.0, -0.5
    else:
        aligner.substitution_matrix = substitution_matrices.load("BLOSUM62")
        aligner.open_gap_score, aligner.extend_gap_score = -10.0, -0.5
    indices = aligner.align(source_sequence, target_sequence)[0].indices
    return [(int(s), int(t)) for s, t in zip(indices[0], indices[1]) if s >= 0 and t >= 0]


def map_trace_states(reference_chain, moving_chain, *, stable_residue_limit=None):
    """Fit moving onto a stable reference core, then return a common residue map."""
    fit = align_trace(moving_chain, reference_chain, source_limit=stable_residue_limit,
                      target_limit=stable_residue_limit)
    pairs = sequence_pairs(moving_chain, reference_chain)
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
