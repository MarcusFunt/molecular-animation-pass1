"""Geometry-preserving display interpolation for coarse protein trajectories.

Source samples are copied exactly. Inserted poses are modeled display data;
they do not become additional simulation samples or establish kinetics.
"""

import math


def _internal(points, np):
    lengths = [float(np.linalg.norm(points[i] - points[i - 1])) for i in range(1, len(points))]
    if any(not math.isfinite(length) or length <= 1e-8 for length in lengths):
        raise ValueError("backbone has a zero or nonfinite bond length")
    angles, torsions = [], []
    for i in range(2, len(points)):
        left, right = points[i - 2] - points[i - 1], points[i] - points[i - 1]
        scale = np.linalg.norm(left) * np.linalg.norm(right)
        if np.linalg.norm(np.cross(left, right)) <= 1e-8 * scale:
            raise ValueError("collinear backbone angles cannot define a torsion")
        cosine = float(np.dot(left, right) / scale)
        angles.append(math.acos(max(-1.0, min(1.0, cosine))))
    for i in range(3, len(points)):
        axis = points[i - 1] - points[i - 2]
        axis /= np.linalg.norm(axis)
        normal = np.cross(points[i - 2] - points[i - 3], axis)
        normal /= np.linalg.norm(normal)
        side = np.cross(normal, axis)
        direction = (points[i] - points[i - 1]) / lengths[i - 1]
        torsions.append(math.atan2(float(np.dot(direction, normal)), float(np.dot(direction, side))))
    return lengths, angles, torsions


def _construct(lengths, angles, torsions, np):
    points = [np.zeros(3), np.array([lengths[0], 0.0, 0.0])]
    points.append(points[1] + lengths[1] * np.array([-math.cos(angles[0]), math.sin(angles[0]), 0.0]))
    for i in range(3, len(lengths) + 1):
        axis = points[i - 1] - points[i - 2]
        axis /= np.linalg.norm(axis)
        normal = np.cross(points[i - 2] - points[i - 3], axis)
        normal /= np.linalg.norm(normal)
        side = np.cross(normal, axis)
        theta, phi = angles[i - 2], torsions[i - 3]
        direction = (-math.cos(theta) * axis + math.sin(theta)
                     * (math.cos(phi) * side + math.sin(phi) * normal))
        points.append(points[i - 1] + lengths[i - 1] * direction)
    return np.asarray(points, dtype=float)


def _rigid_fit(source, target, np):
    a, b = source.mean(axis=0), target.mean(axis=0)
    u, _, vh = np.linalg.svd((source - a).T @ (target - b))
    correction = np.eye(3)
    correction[2, 2] = 1.0 if np.linalg.det(u @ vh) >= 0 else -1.0
    rotation = u @ correction @ vh
    return (source - a) @ rotation + b


def interpolate_backbone(first, second, fraction):
    """Interpolate lengths, angles and wrapped torsions, then fit display pose."""
    try:
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("backbone display interpolation requires NumPy") from exc
    a, b = np.asarray(first, dtype=float), np.asarray(second, dtype=float)
    if a.shape != b.shape or a.ndim != 2 or a.shape[0] < 4 or a.shape[1] != 3 or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("backbone endpoints must be matching finite Nx3 arrays with N >= 4")
    if not isinstance(fraction, (int, float)) or not math.isfinite(fraction) or not 0 <= fraction <= 1:
        raise ValueError("interpolation fraction must be in [0,1]")
    if fraction == 0:
        return a.tolist()
    if fraction == 1:
        return b.tolist()
    la, aa, ta = _internal(a.copy(), np)
    lb, ab, tb = _internal(b.copy(), np)
    if not all(math.isfinite(x) for seq in (la, aa, ta, lb, ab, tb) for x in seq):
        raise ValueError("degenerate backbone cannot be interpolated")
    lengths = [x + fraction * (y - x) for x, y in zip(la, lb)]
    angles = [x + fraction * (y - x) for x, y in zip(aa, ab)]
    torsions = [x + fraction * math.atan2(math.sin(y - x), math.cos(y - x)) for x, y in zip(ta, tb)]
    reconstructed = _construct(lengths, angles, torsions, np)
    return _rigid_fit(reconstructed, a * (1 - fraction) + b * fraction, np).tolist()


def resample_display(prepared, *, first_source_frame, last_source_frame, substeps=2, adaptive=False,
                     max_substeps=4, displacement_threshold=4.0, nonlocal_threshold=3.0):
    """Create a separately labelled display sequence from source-aligned C-alpha samples."""
    if type(substeps) is not int or not 1 <= substeps <= 4:
        raise ValueError("substeps must be an integer from one through four")
    if type(adaptive) is not bool or type(max_substeps) is not int or not substeps <= max_substeps <= 8:
        raise ValueError("invalid adaptive substep limit")
    indices = prepared.get("source_frame_indices")
    times = prepared.get("physical_times_ps")
    coordinates = prepared.get("coordinates")
    if not isinstance(indices, list) or not isinstance(times, list) or not isinstance(coordinates, list) or not len(indices) == len(times) == len(coordinates):
        raise ValueError("source frame indices, times and coordinates must match")
    selected = [(i, f, times[i], coordinates[i]) for i, f in enumerate(indices)
                if first_source_frame <= f <= last_source_frame]
    if len(selected) < 2 or selected[0][1] != first_source_frame or selected[-1][1] != last_source_frame:
        raise ValueError("requested source interval is not fully represented")
    frames, display_times, mapping, intervals = [], [], [], []
    for left, right in zip(selected, selected[1:]):
        _, fa, ta, a = left
        _, fb, tb, b = right
        count = substeps
        while True:
            candidates = [a if step == 0 else interpolate_backbone(a, b, step / count)
                          for step in range(count)] + [b]
            largest = max(math.dist(p, q) for first, second in zip(candidates, candidates[1:])
                          for p, q in zip(first, second))
            if not adaptive or largest <= displacement_threshold or count >= max_substeps:
                break
            count += 1
        intervals.append({"source_frames": [fa, fb], "substeps": count,
                          "max_display_displacement_angstrom": largest})
        for step in range(count):
            fraction = step / count
            frames.append(candidates[step])
            display_times.append(ta + fraction * (tb - ta))
            mapping.append({"source_frame": fa if step == 0 else None,
                "bracketing_source_frames": [fa, fb], "fraction": fraction,
                "kind": "source_sample" if step == 0 else "modeled_display_interpolation"})
    _, final_frame, final_time, final_coords = selected[-1]
    frames.append(final_coords)
    display_times.append(final_time)
    mapping.append({"source_frame": final_frame, "bracketing_source_frames": [final_frame, final_frame],
                    "fraction": 0.0, "kind": "source_sample"})
    steps = [math.dist(a, b) for first, second in zip(frames, frames[1:]) for a, b in zip(first, second)]
    bonds = [math.dist(a, b) for frame in frames for a, b in zip(frame, frame[1:])]
    nonlocal_distances = [math.dist(frame[i], frame[j]) for frame in frames
                          for i in range(len(frame)) for j in range(i + 3, len(frame))]
    warnings = [{"display_frame_from": i + 1, "display_frame_to": i + 2,
        "max_displacement_angstrom": max(math.dist(a, b) for a, b in zip(frames[i], frames[i + 1]))}
        for i in range(len(frames) - 1)
        if max(math.dist(a, b) for a, b in zip(frames[i], frames[i + 1])) > displacement_threshold]
    report = {"schema_version": 1, "source_interval": [first_source_frame, last_source_frame],
        "source_sample_count": len(selected), "display_frame_count": len(frames),
        "minimum_substeps_per_source_interval": substeps, "adaptive": adaptive,
        "interval_substeps": intervals,
        "method": "interpolate CA bond lengths, angles and shortest wrapped torsions; rigidly fit each display pose",
        "display_displacement_threshold_angstrom": displacement_threshold,
        "max_adjacent_display_displacement_angstrom": max(steps), "display_continuity_warnings": warnings,
        "ca_neighbor_range_angstrom": [min(bonds), max(bonds)],
        "nonlocal_selection": "CA pairs with sequence separation >= 3", "nonlocal_threshold_angstrom": nonlocal_threshold,
        "minimum_nonlocal_distance_angstrom": min(nonlocal_distances),
        "nonlocal_screen_passed": min(nonlocal_distances) >= nonlocal_threshold,
        "source_max_adjacent_displacement_angstrom": max(math.dist(a, b) for left, right in zip(selected, selected[1:])
            for a, b in zip(left[3], right[3])),
        "limitations": ["Inserted poses are modeled for display; their times are linear estimates between saved samples.",
            "C-alpha geometry and a coarse nonlocal distance screen do not establish atomic validity or physical dynamics."]}
    result = {**prepared, "coordinates": frames, "physical_times_ps": display_times,
        "source_frame_indices": [row["source_frame"] for row in mapping], "display_frame_mapping": mapping,
        "model_numbers": list(range(1, len(frames) + 1)),
        "display_interpolation": report,
        "diagnostics": {**prepared.get("diagnostics", {}), "frame_count": len(frames),
            "max_adjacent_displacement_angstrom": max(steps), "continuity_warning_threshold_angstrom": displacement_threshold,
            "continuity_warnings": warnings, "ca_neighbor_range_angstrom": [min(bonds), max(bonds)]}}
    if "coordinate_mappings" in result:
        source_mappings = result.pop("coordinate_mappings")
        result["source_coordinate_mappings"] = [source_mappings[i] for i, *_ in selected]
    result["limitations"] = list(prepared.get("limitations", [])) + report["limitations"]
    return result, report
