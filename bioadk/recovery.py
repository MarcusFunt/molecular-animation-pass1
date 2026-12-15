"""Exercise interruption and resumption against a real Blender render."""

from pathlib import Path
import shutil
import subprocess
import time

from .media import encode_review
from .rendering import exclusive_render_lock, frame_reusable, render_identity, render_sequence
from .worker import atomic_json, sha256_file


def exercise_recovery(scene, output, *, frames, profile, blender, ffmpeg, ffprobe):
    scene, output, blender = Path(scene).resolve(), Path(output).resolve(), Path(blender).resolve()
    if output.exists():
        raise ValueError("recovery output already exists")
    if not scene.is_file() or not blender.is_file() or len(frames) < 4:
        raise ValueError("recovery requires an existing scene, Blender and at least four frames")
    output.mkdir(parents=True)
    frame_dir = output / "frames"
    frame_dir.mkdir()
    job = "interrupt"
    identity = render_identity(scene, profile, blender)
    manifest_path = frame_dir / "manifest-interrupt.json"
    atomic_json(manifest_path, {"schema_version": 1, "scene_path": str(scene),
                               "scene_sha256": sha256_file(scene), "identity": identity,
                               "frames": frames, "profile": profile})
    request_path = frame_dir / "request-interrupt.json"
    atomic_json(request_path, {"schema_version": 1, "job_id": job, "operation": "render",
                               "input_manifest": str(manifest_path), "output_dir": str(frame_dir),
                               "required_artifacts": ["interrupt.json"], "profile_id": "native-workbench-1"})
    script = Path(__file__).with_name("blender_worker.py").resolve()
    command = [str(blender), "--background", "--factory-startup", "--python-exit-code", "1",
               "--python", str(script), "--", str(request_path)]
    kwargs = {"identity": identity, "width": profile["width"], "height": profile["height"]}
    with exclusive_render_lock(frame_dir, job), (output / "interrupted-worker.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 60
        try:
            while time.monotonic() < deadline:
                ready = [f for f in frames[:2] if frame_reusable(frame_dir / f"frame_{f:04d}.png",
                                                                 frame_number=f, **kwargs)]
                if len(ready) == 2:
                    break
                if process.poll() is not None:
                    raise RuntimeError("render exited before the intended interruption")
                time.sleep(0.02)
            else:
                raise RuntimeError("timed out waiting for two complete frames")
            if process.poll() is not None:
                raise RuntimeError("render finished before interruption")
            process.terminate()
            process.wait(timeout=15)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=15)
    valid_before = [f for f in frames if frame_reusable(frame_dir / f"frame_{f:04d}.png",
                                                        frame_number=f, **kwargs)]
    if len(valid_before) < 2 or len(valid_before) == len(frames):
        raise RuntimeError("interruption did not leave a partial render with at least two valid frames")
    truncated = valid_before[1]
    with (frame_dir / f"frame_{truncated:04d}.png").open("r+b") as stream:
        stream.truncate(64)
    resume = render_sequence(scene, frame_dir, frames, profile, blender, "native-workbench-1")
    expected_reuse = [f for f in valid_before if f != truncated]
    if resume["reused_frames"] != expected_reuse or truncated not in resume["rendered_frames"]:
        raise RuntimeError("resume did not reuse exactly the intact frames and replace the truncated frame")
    video = encode_review(frame_dir, output / "recovered.mp4", frames=frames, identity=identity,
                          width=profile["width"], height=profile["height"], fps=profile["fps"],
                          ffmpeg=ffmpeg, ffprobe=ffprobe)
    changed_dir = output / "changed-profile"
    changed_dir.mkdir()
    subset = frames[:2]
    for frame in subset:
        for extension in ("png", "json"):
            name = f"frame_{frame:04d}.{extension}"
            shutil.copy2(frame_dir / name, changed_dir / name)
    changed_profile = dict(profile, width=profile["width"] + 2)
    changed = render_sequence(scene, changed_dir, subset, changed_profile, blender, "native-workbench-1")
    if changed["reused_frames"] or changed["rendered_frames"] != subset:
        raise RuntimeError("changed render profile reused stale frames")
    result = {"schema_version": 1, "interrupted_before_completion": True,
              "interrupted_exit_code": process.returncode, "valid_before_truncation": valid_before,
              "truncated_frame": truncated, "resume": resume, "video": video,
              "changed_profile": changed, "interrupted_command": command}
    atomic_json(output / "recovery-report.json", result)
    return result
