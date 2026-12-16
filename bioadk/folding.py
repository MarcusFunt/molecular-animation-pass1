"""Package the documented Chignolin folding interval as a reviewable shot."""

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time

from .contracts import stage_identities, validate
from .media import encode_review
from .pilot import _request
from .rendering import render_sequence
from .worker import atomic_json, run_worker, sha256_file


def run_folding(output, *, source_dir, science_python, blender, ffmpeg, ffprobe, width=640, height=360):
    output = Path(output).resolve()
    source_dir = Path(source_dir).resolve()
    science_python = Path(science_python).resolve()
    for path in (science_python, Path(blender), Path(ffmpeg), Path(ffprobe)):
        if not path.is_file():
            raise ValueError(f"required executable does not exist: {path}")
    if output.exists():
        raise ValueError("folding output already exists; choose a new directory")
    if any(type(x) is not int or x <= 0 or x % 2 for x in (width, height)):
        raise ValueError("preview dimensions must be positive even integers")
    started = time.monotonic()
    command = [str(science_python), "-m", "bioadk.folding_extract", "--source-dir", str(source_dir),
               "--output", str(output)]
    try:
        process = subprocess.run(command, cwd=Path(__file__).resolve().parents[1], capture_output=True,
                                 text=True, errors="replace", timeout=300)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("folding extraction timed out") from exc
    output.mkdir(parents=True, exist_ok=True)
    (output / "extraction.log").write_text(process.stdout + "\n--- stderr ---\n" + process.stderr, encoding="utf-8")
    if process.returncode:
        raise RuntimeError(f"folding extraction failed; see {output / 'extraction.log'}")
    prepared_path = output / "display-prepared.json"
    prepared = json.loads(prepared_path.read_text(encoding="utf-8"))
    analysis = json.loads((output / "analysis.json").read_text(encoding="utf-8"))
    continuity = json.loads((output / "display-continuity.json").read_text(encoding="utf-8"))
    frame_count = len(prepared["coordinates"])
    prepared_hash = sha256_file(prepared_path)
    jobs = output / "jobs"
    jobs.mkdir()
    run_worker(_request(jobs, "probe", "probe", None, "environment.json"), blender, timeout=120)
    environment = json.loads((jobs / "environment.json").read_text(encoding="utf-8"))
    profile = {"engine": "BLENDER_WORKBENCH", "width": width, "height": height, "fps": 24}
    camera = {"type": "orthographic", "placement": "automatic fixed view from all source coordinates"}
    identities = stage_identities(asset_hashes=analysis["input_sha256"],
        selected_assets=sorted(analysis["input_sha256"]), mapping={"reference_chain": "A", "atom": "CA"},
        preparation={"source_interval": [0, 119], "display_mapping": prepared["display_frame_mapping"],
                     "alignment": "5AWL C-alpha Kabsch; internal-coordinate display interpolation"},
        motion={"type": "trajectory_with_modeled_display_interpolation", "evidence": "simulated",
                "display_times_ps": prepared["physical_times_ps"]},
        camera=camera, render=profile, tools={"preparation": analysis["software"],
            "blender": environment["build_hash"], "renderer": profile["engine"]})
    created = datetime.now(timezone.utc).isoformat()
    shot = {"schema_version": 1, "id": "chignolin-folding", "learning_goal": "Show a documented simulated Chignolin folding event",
            "asset_ids": ["iida-v0.2-topology", "iida-v0.2-trajectory", "pdb:5AWL"],
            "motion_id": identities["motion"], "camera": camera, "frame_start": 1, "frame_end": frame_count,
            "fps": 24, "review_requirements": ["scientific", "visual"], "created_at": created}
    validate("shot", shot)
    atomic_json(output / "shot.json", shot)
    atomic_json(output / "identities.json", identities)
    atomic_json(output / "sources.json", {"schema_version": 1, "source": "Iida, Molecular dynamics trajectories of protein folding, v0.2",
        "doi": "https://doi.org/10.5281/zenodo.6349893", "license": "CC BY 4.0, per Pass 1 source register",
        "reference": "https://www.rcsb.org/structure/5AWL", "input_sha256": analysis["input_sha256"],
        "input_paths": analysis["input_paths"], "evidence": "simulated",
        "notes": ["Selected Chignolin nvt_prod_2 frames 0–119, ending at the first sample meeting the declared folded screen.",
                  "All 120 selected source samples are retained; inserted frames are modeled display poses with estimated times, not simulation samples.",
                  "The full 0–150 source analysis and original coordinates remain in analysis.json and prepared.json.",
                  "Minimum-image reconstruction and 5AWL C-alpha alignment precede internal-coordinate display interpolation."]})
    build_manifest = jobs / "build-manifest.json"
    atomic_json(build_manifest, {"schema_version": 1, "prepared_path": str(prepared_path), "prepared_sha256": prepared_hash,
                                 "fps": 24, "render": {"width": width, "height": height}, "scale": 0.1})
    run_worker(_request(jobs, "build", "build", build_manifest, "scene.blend"), blender, timeout=180)
    scene = jobs / "scene.blend"
    scene_hash = sha256_file(scene)
    inspect_manifest = jobs / "inspect-manifest.json"
    atomic_json(inspect_manifest, {"schema_version": 1, "prepared_path": str(prepared_path),
        "prepared_sha256": prepared_hash, "scene_path": str(scene), "scene_sha256": scene_hash,
        "frames": sorted({1, (frame_count + 1) // 2, frame_count}), "tolerance_scene_units": 0.00001})
    run_worker(_request(jobs, "inspect", "inspect", inspect_manifest, "inspection.json"), blender, timeout=180)
    frames = list(range(1, frame_count + 1))
    rendered = render_sequence(scene, output / "frames", frames, profile, blender, "native-workbench-1")
    video = encode_review(output / "frames", output / "review.mp4", frames=frames, identity=rendered["identity"],
                          width=width, height=height, fps=24, ffmpeg=ffmpeg, ffprobe=ffprobe)
    atomic_json(output / "media-validation.json", video)
    science = {"schema_version": 1, "id": "chignolin-scientific-review", "review_type": "scientific",
        "reviewer": "unassigned", "artifact_hash": prepared_hash, "decision": "unreviewed",
        "observations": ["Simulated Chignolin interval with retained source frame indices and times; see analysis.json and analysis.png."],
        "unresolved_issues": ["Independent scientific review is required.", "A single trajectory event does not establish a general folding rate."],
        "created_at": created}
    visual = {"schema_version": 1, "id": "chignolin-visual-review", "review_type": "visual",
        "reviewer": "unassigned", "artifact_hash": video["sha256"], "decision": "unreviewed",
        "observations": ["C-alpha trace uses labeled display-only internal-coordinate interpolation; see display-continuity.json."],
        "unresolved_issues": ["Human playback and visual approval are pending.",
            "Source samples retain their original spacing in time; inserted poses are modeled and require playback review."],
        "created_at": created}
    validate("review", science)
    validate("review", visual)
    atomic_json(output / "scientific-review.json", science)
    atomic_json(output / "visual-review.json", visual)
    report = {"status": "completed", "technical_status": "passed", "scientific_review": "unreviewed",
        "visual_review": "unreviewed", "output_dir": str(output), "frame_count": frame_count,
        "duration_seconds": frame_count / 24, "source_time_ps": [prepared["physical_times_ps"][0], prepared["physical_times_ps"][-1]],
        "prepared_sha256": prepared_hash, "scene_sha256": scene_hash, "video_sha256": video["sha256"],
        "render": rendered, "extraction_command": command, "elapsed_seconds": time.monotonic() - started,
        "source_continuity_warnings": analysis["continuity_warnings"],
        "continuity_warnings": continuity["display_continuity_warnings"],
        "display_continuity": continuity,
        "limits": ["Scientific and visual approval remain unreviewed.",
                   "Inserted display poses are modeled and do not provide additional simulation evidence.",
                   "Device, RAM and VRAM use have not been independently measured."]}
    atomic_json(output / "run.json", report)
    return report
