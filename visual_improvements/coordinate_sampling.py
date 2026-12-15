"""Numerical helpers for the independent Pass 1 display tests."""
import numpy as np


def resample_coordinates(coordinates, count=47):
    """Linearly resample finite coordinate frames, preserving both endpoints."""
    q = np.asarray(coordinates, dtype=np.float64)
    if q.ndim < 2 or len(q) < 2 or q.size == 0:
        raise ValueError("At least two nonempty coordinate frames are required")
    if not isinstance(count, (int, np.integer)) or count < 2:
        raise ValueError("At least two output samples are required")
    if not np.isfinite(q).all():
        raise ValueError("Coordinates must be finite")
    result = []
    for t in np.linspace(0, len(q) - 1, count):
        i = min(int(t), len(q) - 2)
        fraction = t - i
        result.append((1 - fraction) * q[i] + fraction * q[i + 1])
    return np.asarray(result)


def displacement_metrics(coordinates):
    q = np.asarray(coordinates, dtype=np.float64)
    if q.ndim != 3 or q.shape[0] < 2 or q.shape[2] != 3 or not np.isfinite(q).all():
        raise ValueError("Expected finite frames by atoms by three coordinates")
    distances = np.linalg.norm(np.diff(q, axis=0), axis=2)
    return {
        "max_step_A": float(distances.max()),
        "max_step_from_frame_1_based": int(np.unravel_index(distances.argmax(), distances.shape)[0] + 1),
        "rms_step_A": np.sqrt(np.mean(distances**2, axis=1)).tolist(),
    }
