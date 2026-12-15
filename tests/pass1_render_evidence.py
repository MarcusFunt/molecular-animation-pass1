"""Verify that a render produced its own numbered frames."""

from pathlib import Path


def expected_frames(folder, count, suffix=".png"):
    if count < 1:
        raise ValueError("A frame sequence must contain at least one frame")
    return [Path(folder) / f"frame_{i:04d}{suffix}" for i in range(1, count + 1)]


def frame_state(paths):
    """Capture file identity before rendering, including existing frames."""
    state = {}
    for path in map(Path, paths):
        try:
            stat = path.stat()
            state[str(path)] = (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
        except FileNotFoundError:
            state[str(path)] = None
    return state


def check_fresh_frames(before, paths):
    """Reject missing, empty, or unchanged frames after a fresh render."""
    after = frame_state(paths)
    stale = [str(path) for path in paths
             if after[str(path)] is None or after[str(path)][0] == 0
             or after[str(path)] == before.get(str(path))]
    if stale:
        raise ValueError("Render did not produce fresh frames: " + ", ".join(stale[:8]))
    return {"fresh_frames": len(paths)}


def render_frames(root, name):
    """Declare the numbered outputs consumed by each sequence review."""
    root = Path(root)
    renders = root / "renders"
    folders = {
        "blender_workbench": [("workbench", 24)],
        "mechanical_repeating_cycle": [("mechanical_cycle", 96)],
        "nodebpy_databpy_reopen_animation": [("nodebpy_animation", 24)],
        "proteinblender_morphset_render": [("proteinblender_morphset", 24)],
        "adk_molecular_motion": [("adk_morph", 24)],
        "openmm_trajectory_playback": [("openmm_trajectory", 10)],
        "proteinblender_domain_render": [("proteinblender_domain", 24)],
        "adk_relaxed_motion": [("adk_relaxed", 24)],
        "adk_deposited_md": [("f03_trajectory", 24)],
        "chignolin_folding": [("chignolin_folding", 24)],
        "fixture_scale": [("F04", 24), ("F05", 3)],
        "simularium_viewer": [("simularium_viewer", 24)],
        "molstories_viewer": [("molstories_viewer", 24)],
        "molecular_benchmark": [("molecular_benchmark/BLENDER_WORKBENCH", 48),
                               ("molecular_benchmark/BLENDER_EEVEE", 48)],
        "production_segment_review": [("molecular_production_segment/CYCLES_review", 24)],
        "cycles_exr_review": [("molecular_benchmark/CYCLES_review", 3)],
        "amadeus_challenges_render": [("amadeus_hinge", 24), ("amadeus_morph", 24),
                                       ("amadeus_f03", 24), ("amadeus_cycle", 96)],
    }
    paths = [p for folder, count in folders.get(name, [])
             for p in expected_frames(renders / folder, count)]
    if name == "molecular_benchmark":
        paths.extend(expected_frames(renders / "molecular_benchmark/CYCLES", 3, ".exr"))
    if name == "production_segment":
        paths.extend(expected_frames(renders / "molecular_production_segment/CYCLES", 24, ".exr"))
    return paths


def scene_inputs(root, name):
    """Declare saved scenes and intermediate frames consumed by downstream tests."""
    root = Path(root)
    scenes = {
        "proteinblender_morphset_render": ["proteinblender_morphset.blend"],
        "proteinblender_domain_render": ["proteinblender_domain.blend"],
        "nodebpy_databpy_reopen_animation": ["nodebpy_databpy.blend"],
        "databpy_reopen": ["nodebpy_databpy.blend"],
        "saved_scene_rotation": ["workbench_rotation.blend"],
        "saved_scene_domains": ["proteinblender_domain.blend"],
    }
    paths = [root / "tests" / p for p in scenes.get(name, [])]
    if name == "cellpack_geometry_check":
        paths.append(root / "repositories/cellpack/out/spheres_in_a_box/spheresSST"
                     / "results_spheres_in_a_box_default_1.0.0_seed_0.simularium")
    if name == "lossless_encode":
        paths.extend(expected_frames(root / "renders/workbench", 24))
    if name == "production_segment_review":
        paths.extend(expected_frames(root / "renders/molecular_production_segment/CYCLES", 24, ".exr"))
    if name == "cycles_exr_review":
        paths.extend(expected_frames(root / "renders/molecular_benchmark/CYCLES", 3, ".exr"))
    return paths


def collect_inputs(root, name, cwd, profile=None, extra=()):
    """Collect the same inputs used by the runner before deciding on reuse."""
    import subprocess
    from pass1_fingerprint import inventory, repository_inventory, source_inventory

    root = Path(root).resolve()
    workdir = Path(cwd).resolve()
    declared = [*scene_inputs(root, name), *extra]
    record = {"project": source_inventory(root, profile), "declared": inventory(declared)}
    complete = all(value is not None for value in record["declared"].values())
    repo_root = root / "repositories"
    repo = None
    if workdir.is_relative_to(repo_root):
        relative = workdir.relative_to(repo_root)
        if relative.parts:
            repo = repo_root / relative.parts[0]
    if name in ("amadeus_challenges_prepare", "amadeus_challenges_render"):
        repo = repo_root / "Molecular_Animation"
    if repo is not None:
        try:
            record["repository"] = repository_inventory(repo)
        except (OSError, subprocess.SubprocessError) as exc:
            record["repository"] = {"unverified": str(exc)}
            return record, False
    return record, complete
