"""Reproduce the corrected Pass 1 evidence in a new directory."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

import psutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True,
                        help="Existing Pass 1 data root with assets and reports")
    parser.add_argument("--output", type=Path, required=True, help="New evidence directory")
    parser.add_argument("--blender", type=Path, required=True)
    parser.add_argument("--science-python", type=Path, required=True)
    parser.add_argument("--mn-profile", type=Path, required=True,
                        help="Isolated Blender profile with pass1local Molecular Nodes")
    parser.add_argument("--pb-profile", type=Path, required=True,
                        help="Isolated Blender profile with pass1local ProteinBlender")
    parser.add_argument("--pb-scene", type=Path, required=True,
                        help="Saved ProteinBlender domain test scene")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    scripts = root/"visual_improvements"
    data = args.data_root.resolve()
    out = args.output.resolve()
    if out.exists():
        parser.error("Output must be a new directory")
    for f in (args.blender, args.science_python, args.pb_scene):
        if not f.is_file():
            parser.error(f"Missing file {f}")
    for p in (data, args.mn_profile, args.pb_profile):
        if not p.is_dir():
            parser.error(f"Missing directory {p}")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not shutil.which("ffprobe"):
        parser.error("ffmpeg and ffprobe must be on PATH")

    def profile_env(profile):
        profile = profile.resolve()
        env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        for key, sub in (("BLENDER_USER_RESOURCES",""), ("BLENDER_USER_CONFIG","config"),
                         ("BLENDER_USER_SCRIPTS","scripts"),
                         ("BLENDER_USER_EXTENSIONS","extensions"),
                         ("BLENDER_USER_DATAFILES","datafiles")):
            env[key] = str(profile/sub) if sub else str(profile)
        return env

    py = [args.science_python, "-B"]
    blender = [args.blender, "-b", "--python-exit-code", "1", "--python"]
    d = out/"data"
    scenes = out/"runs"
    pb = out/"proteinblender-controls"
    mn = out/"f02-molecularnodes"
    tasks = []
    def add(name, command, profile=None):
        tasks.append((name, list(map(str, command)), profile))
    add("refine", py+[scripts/"refine_path.py", "--root", data, "--out", d])
    add("science", py+[scripts/"prepare_science.py", "--root", data, "--out", d])
    add("rig-path", blender+[scripts/"extract_rig.py", "--", args.pb_scene.resolve(), d/"rig-path.json"], args.pb_profile)
    add("controller-check", blender+[scripts/"verify_proteinblender_controls.py", "--",
        args.pb_scene.resolve(), pb], args.pb_profile)
    add("rig-display-validation", py+[scripts/"validate_rig_display.py", "--display", d/"rig-path.json",
        "--controls", pb/"control-check.json", "--output", out/"rig-display-validation.json"])
    add("display", py+[scripts/"prepare.py", "--root", data, "--out", d])
    add("source-audit", py+[scripts/"audit_scientific_sources.py", "--root", data, "--run", out])
    add("science-validation", py+[scripts/"validate_science.py", "--root", data, "--data", d,
                                  "--output", out/"scientific-validation.json"])
    add("openmm-scene", blender+[scripts/"render.py", "--", d/"display.json", scenes/"openmm",
                                  "openmm", "--scene-only"], args.mn_profile)
    add("assembly-scene", blender+[scripts/"assembly_review.py", "--", d/"display.json",
                                    scenes/"assembly", "--scene-only"], args.mn_profile)
    add("assembly-reopen", blender+[scripts/"verify_assembly_scene.py", "--",
             scenes/"assembly/assembly.blend", scenes/"assembly/orbit_spec.json",
             out/"assembly-reopen.json"], args.mn_profile)
    add("rig-scene", blender+[scripts/"render.py", "--", d/"display.json", scenes/"rig",
                               "rig", "--scene-only"], args.pb_profile)
    for kind in ("openmm", "assembly", "rig"):
        add(kind+"-render", blender+[scripts/"render_saved_scene.py", "--",
            scenes/kind/(kind+".blend"), scenes/kind, "full"], args.mn_profile)
    add("compose", py+[scripts/"compose.py", "--base", out, "--only", "openmm,assembly,rig"])
    add("media-validation", py+[scripts/"validate_closure_media.py", "--run", out])
    add("f02-prepare", py+[scripts/"prepare_f02_mn.py", "--root", data, "--run", out])
    add("f02-render", blender+[scripts/"render_f02_mn.py", "--", mn], args.mn_profile)
    add("f02-reopen", blender+[scripts/"verify_f02_mn.py", "--", mn], args.mn_profile)
    add("f02-encode", [ffmpeg, "-v", "error", "-y", "-framerate", "24", "-i",
         mn/"frames/frame_%04d.png", "-frames:v", "47", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-an", mn/"f02-molecularnodes.mp4"])
    add("output-verification", py+[root/"tests/verify_closure_outputs.py", "--run", out,
        "--output", out/"output-verification.json"])
    add("unit-check", py+["-m", "unittest", "discover", "-s", root/"tests", "-p", "test_closure_checks.py", "-v"])
    add("sampling-check", py+["-m", "unittest", "discover", "-s", root/"tests", "-p", "test_coordinate_sampling.py", "-v"])
    add("evidence-check", py+["-m", "unittest", "discover", "-s", root/"tests", "-p", "test_pass1_evidence.py", "-v"])
    if args.dry_run:
        for name, cmd, _ in tasks:
            print(name, subprocess.list2cmdline(cmd))
        return 0
    if shutil.disk_usage(out.parent).free < 25*1024**3:
        parser.error("At least 25 GiB free is required for this run")
    out.mkdir(parents=True)
    d.mkdir()
    (out/"logs").mkdir()
    results = []
    def record():
        (out/"closure-run.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    for name, cmd, profile in tasks:
        env = profile_env(profile) if profile else dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        entry = {"id":name, "command":cmd, "status":"running"}
        results.append(entry)
        record()
        start = time.monotonic()
        with (out/"logs"/(name+".log")).open("wb") as stream:
            proc = subprocess.Popen(cmd, cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
            while proc.poll() is None:
                low_gpu = False
                try:
                    query = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                                           capture_output=True, text=True, timeout=5)
                    low_gpu = bool(query.returncode == 0 and query.stdout.strip()
                                   and min(int(n) for n in query.stdout.split()) < 512)
                except (OSError, ValueError, subprocess.SubprocessError):
                    pass
                if psutil.virtual_memory().available < 2*1024**3 or low_gpu or shutil.disk_usage(out).free < 25*1024**3:
                    children = psutil.Process(proc.pid).children(recursive=True)
                    for child in reversed(children):
                        try: child.terminate()
                        except psutil.NoSuchProcess: pass
                    proc.terminate()
                    proc.wait(timeout=30)
                    entry["reason"] = "Resource reserve breached"
                    break
                time.sleep(5)
        entry.update(exit_code=proc.returncode, seconds=round(time.monotonic()-start, 2),
                     status="passed" if proc.returncode == 0 and "reason" not in entry else "failed")
        record()
        print(name, entry["status"], flush=True)
        if entry["status"] != "passed":
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
