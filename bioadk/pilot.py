"""Build the recorded AdK modeled-path pilot without changing its inputs."""

from datetime import datetime, timezone
import platform
from pathlib import Path
import time

from .contracts import stage_identities, validate
from .media import encode_review
from .preparation import prepare_transition
from .rendering import render_sequence
from .worker import atomic_json, run_worker, sha256_file


_PASS1_ADK_HASHES = {
    "4AKE": "fcb2ff49a3e255797fee277ce28e0acace67f6e6ddf432841f8451f00cbde9e9",
    "1AKE": "01f41b1b42318a1a5df7f650dbab881677aa0e8d825f7c42dd26ae16a94c0948",
    "adk_path": "d8eef088d10d740e2e7cf78f424bac563793995210d05c0b652353a473775a5a",
}


def _request(jobs, job_id, operation, manifest, artifact):
    return {"schema_version": 1, "job_id": job_id, "operation": operation,
            "input_manifest": str(manifest) if manifest else None, "output_dir": str(jobs),
            "required_artifacts": [artifact], "profile_id": "native-workbench-1"}


def run_pilot(output, *, blender, ffmpeg, ffprobe, root=None, width=640, height=360):
    """Produce a technically checked pilot; human review remains unreviewed."""
    root = Path(root or Path(__file__).resolve().parents[1]).resolve()
    output = Path(output).resolve()
    inputs = {"4AKE": root / "assets" / "4AKE.cif", "1AKE": root / "assets" / "1AKE.cif",
              "adk_path": root / "assets" / "adk_relaxed_ca.pdb"}
    if any(not p.is_file() for p in inputs.values()):
        raise ValueError("Pass 1 AdK endpoint and modeled path files are required")
    for executable in (blender, ffmpeg, ffprobe):
        if not Path(executable).is_file():
            raise ValueError(f"required executable does not exist: {executable}")
    if output.exists():
        raise ValueError("pilot output already exists; choose a new directory to preserve previous work")
    if any(type(x) is not int or x <= 0 or x % 2 for x in (width, height)):
        raise ValueError("preview width and height must be positive even integers")
    source_hashes = {key: sha256_file(path) for key, path in inputs.items()}
    if source_hashes != _PASS1_ADK_HASHES:
        raise ValueError("AdK inputs differ from the recorded Pass 1 hashes; provenance cannot be assigned")
    started = time.monotonic()
    output.mkdir(parents=True)
    jobs = output / "jobs"
    jobs.mkdir()
    prepared = prepare_transition(inputs["adk_path"], chain="A")
    if prepared["source_sha256"] != source_hashes["adk_path"]:
        raise ValueError("modeled path changed while preparing")
    prepared_path = output / "prepared.json"
    atomic_json(prepared_path, prepared)
    prepared_hash = sha256_file(prepared_path)
    sources = {"schema_version": 1, "sources": [
        {"id": "4AKE", "type": "experimental endpoint", "sha256": source_hashes["4AKE"],
         "local_path": str(inputs["4AKE"]), "url": "https://www.rcsb.org/structure/4AKE", "chain": "A"},
        {"id": "1AKE", "type": "experimental endpoint", "sha256": source_hashes["1AKE"],
         "local_path": str(inputs["1AKE"]), "url": "https://www.rcsb.org/structure/1AKE", "chain": "A"},
        {"id": "adk_path", "type": "modeled path", "sha256": source_hashes["adk_path"],
         "local_path": str(inputs["adk_path"]), "url": "Pass 1 assets/adk_relaxed_ca.pdb", "chain": "A"}],
        "notes": ["Endpoint chain A selections follow the Pass 1 asymmetric-unit mapping; an assembly is not inferred.",
                  "Original structures and generated path are preserved unchanged; see Pass 1 DATA_SOURCES.md for citations and terms.",
                  "The path uses constrained domain interpolation and has no established kinetic timing or validated physical mechanism.",
                  "Pass 1 heavy-atom screening excludes disulfides, ligands, hydrogen and nonstandard bonds; solver convergence is not established."]}
    atomic_json(output / "sources.json", sources)
    run_worker(_request(jobs, "probe", "probe", None, "environment.json"), blender, timeout=120)
    import json
    environment = json.loads((jobs / "environment.json").read_text(encoding="utf-8"))
    profile = {"engine": "BLENDER_WORKBENCH", "width": width, "height": height, "fps": 24}
    camera = {"type": "orthographic", "placement": "automatic fixed view from all modeled coordinates"}
    identities = stage_identities(asset_hashes=source_hashes, selected_assets=sorted(source_hashes),
        mapping={"chain": "A", "atom": "CA"}, preparation={"method": "read_pass1_modeled_models", "version": 1},
        motion={"type": "mapped_transition", "evidence": "modeled", "physical_timing": None},
        camera=camera, render=profile,
        tools={"preparation": {"python": platform.python_version()}, "blender": environment["build_hash"],
               "renderer": profile["engine"]})
    frame_count = prepared["diagnostics"]["frame_count"]
    shot = {"schema_version": 1, "id": "adk-modeled-path-pilot", "learning_goal": "Inspect a modeled AdK conformational transition",
            "asset_ids": ["4AKE", "1AKE", "adk_path"], "motion_id": identities["motion"],
            "camera": camera, "frame_start": 1, "frame_end": frame_count, "fps": 24,
            "review_requirements": ["scientific", "visual"], "created_at": datetime.now(timezone.utc).isoformat()}
    validate("shot", shot)
    atomic_json(output / "shot.json", shot)
    atomic_json(output / "identities.json", identities)
    build_manifest = jobs / "build-manifest.json"
    atomic_json(build_manifest, {"schema_version": 1, "prepared_path": str(prepared_path),
                                 "prepared_sha256": prepared_hash, "fps": 24,
                                 "render": {"width": width, "height": height}, "scale": 0.1})
    run_worker(_request(jobs, "build", "build", build_manifest, "scene.blend"), blender, timeout=180)
    scene_path = jobs / "scene.blend"
    scene_hash = sha256_file(scene_path)
    samples = sorted({1, (frame_count + 1) // 2, frame_count})
    inspect_manifest = jobs / "inspect-manifest.json"
    atomic_json(inspect_manifest, {"schema_version": 1, "prepared_path": str(prepared_path),
                                  "prepared_sha256": prepared_hash, "scene_path": str(scene_path),
                                  "scene_sha256": scene_hash, "frames": samples,
                                  "tolerance_scene_units": 0.00001})
    run_worker(_request(jobs, "inspect", "inspect", inspect_manifest, "inspection.json"), blender, timeout=180)
    frames = list(range(1, frame_count + 1))
    rendered = render_sequence(scene_path, output / "frames", frames, profile, blender, "native-workbench-1")
    video_path = output / "review.mp4"
    video = encode_review(output / "frames", video_path, frames=frames, identity=rendered["identity"],
                          width=width, height=height, fps=24, ffmpeg=ffmpeg, ffprobe=ffprobe)
    atomic_json(output / "media-validation.json", video)
    created = datetime.now(timezone.utc).isoformat()
    science = {"schema_version": 1, "id": "adk-scientific-review", "review_type": "scientific",
               "reviewer": "unassigned", "artifact_hash": prepared_hash, "decision": "unreviewed",
               "observations": ["Modeled path between 4AKE and 1AKE; physical timing and mechanism are not established."],
               "unresolved_issues": ["Independent scientific review is required.", "The preparation is a C-alpha representation; see Pass 1 for heavy-atom screening limitations."],
               "created_at": created}
    visual = {"schema_version": 1, "id": "adk-visual-review", "review_type": "visual",
              "reviewer": "unassigned", "artifact_hash": video["sha256"], "decision": "unreviewed",
              "observations": ["This short engineering preview requires normal-speed human review."],
              "unresolved_issues": ["Human playback and visual approval are pending."], "created_at": created}
    validate("review", science)
    validate("review", visual)
    atomic_json(output / "scientific-review.json", science)
    atomic_json(output / "visual-review.json", visual)
    report = {"status": "completed", "technical_status": "passed", "scientific_review": "unreviewed",
              "visual_review": "unreviewed", "output_dir": str(output), "frame_count": frame_count,
              "duration_seconds": frame_count / 24, "preview_note": "Short engineering pilot; illustrative display timing.",
              "source_hashes": source_hashes, "prepared_sha256": prepared_hash, "scene_sha256": scene_hash,
              "video_sha256": video["sha256"], "sampled_frames": samples, "render": rendered,
              "elapsed_seconds": time.monotonic() - started,
              "limits": ["Not a primary biological deliverable or an approved scientific or visual review.",
                         "Device, RAM and VRAM use have not been independently measured."]}
    atomic_json(output / "run.json", report)
    return report
