"""Small independent checks used by Pass 1 evidence validators."""
import numpy as np


def check_coordinates(actual, expected, actual_ids, expected_ids, tolerance=1e-8):
    a, e = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
    if a.shape != e.shape or a.ndim != 3 or a.shape[-1] != 3:
        raise ValueError(f"Coordinate shape mismatch {a.shape} versus {e.shape}")
    if list(actual_ids) != list(expected_ids) or len(actual_ids) != a.shape[1]:
        raise ValueError("Atom identity or ordering mismatch")
    if not np.isfinite(a).all() or not np.isfinite(e).all():
        raise ValueError("Nonfinite coordinates")
    error = float(np.max(np.abs(a-e)))
    if error > tolerance:
        raise ValueError(f"Coordinate error {error} exceeds {tolerance}")
    return error


def check_summary(measured, claimed, tolerance=1e-10):
    if not np.isfinite([measured, claimed]).all() or abs(measured-claimed) > tolerance:
        raise ValueError("Stored summary disagrees with recomputed measurement")


def check_loop(coordinates, maximum_step, seam_tolerance):
    q = np.asarray(coordinates, dtype=float)
    if q.ndim != 3 or q.shape[0] < 3 or q.shape[-1] != 3 or not np.isfinite(q).all():
        raise ValueError("Invalid loop coordinates")
    steps = np.linalg.norm(np.diff(q, axis=0), axis=-1)
    seam = np.linalg.norm(q[-1]-q[0], axis=-1)
    if steps.max() > maximum_step or seam.max() > seam_tolerance:
        raise ValueError("Abrupt step or nonclosing seam")
    return {"max_step":float(steps.max()), "max_seam":float(seam.max())}


def check_viewport(rgb, minimum_fraction=0.002, color_distance=20):
    """Inspect an isolated molecular render before labels are composited."""
    a = np.asarray(rgb, dtype=float)
    if a.ndim != 3 or a.shape[2] != 3 or not np.isfinite(a).all():
        raise ValueError("Invalid viewport")
    background = np.median(np.concatenate([a[0],a[-1],a[:,0],a[:,-1]]),axis=0)
    mask = np.linalg.norm(a-background,axis=2) > color_distance
    fraction = float(mask.mean())
    if fraction < minimum_fraction:
        raise ValueError("Molecular viewport is empty or too small")
    y,x = np.where(mask)
    bounds = [int(x.min()),int(y.min()),int(x.max()),int(y.max())]
    return {"foreground_fraction":fraction, "bounds_px":bounds,
            "touches_edge":bool(bounds[0]==0 or bounds[1]==0 or
                                bounds[2]==a.shape[1]-1 or bounds[3]==a.shape[0]-1)}


def check_frames(folder, count, size):
    from pathlib import Path
    from PIL import Image
    folder = Path(folder)
    findings = []
    for frame in range(1, count+1):
        path = folder / f"frame_{frame:04d}.png"
        with Image.open(path) as image:
            if image.size != tuple(size):
                raise ValueError(f"Incorrect dimensions in {path}")
            findings.append(check_viewport(np.asarray(image.convert("RGB"))))
    return findings


def check_video_stream(stream, count, size, fps):
    from fractions import Fraction
    if (int(stream["nb_frames"]) != count
            or (int(stream["width"]), int(stream["height"])) != tuple(size)
            or Fraction(stream["avg_frame_rate"]) != fps):
        raise ValueError("Video frame count, dimensions or frame rate mismatch")
