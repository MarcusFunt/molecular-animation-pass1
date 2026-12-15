#!/usr/bin/env python3
"""Pass 1 independent test runner. No Pass 2 integration.

Run with environments/science/Scripts/python.exe tests/run_pass1.py.
Each invocation saves fresh logs, validated outputs and a report in runs/<timestamp>.
Existing input/output paths used by individual tests are not cleaned or deleted.
"""
from __future__ import annotations
import json, os, shutil, subprocess, sys, time, traceback, statistics
from datetime import datetime
from pathlib import Path

ROOT = Path(os.environ.get("PASS1_ROOT", Path(__file__).resolve().parents[1])).resolve()
TESTS = ROOT / "tests"
BLENDER = Path(os.environ.get("PASS1_BLENDER", shutil.which("blender") or "blender"))
PY = Path(os.environ.get("PASS1_ENV_ROOT", ROOT / "environments"))
FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
from pass1_fingerprint import (SCHEMA, digest_file, inventory, fingerprint, reusable)
from pass1_render_evidence import (expected_frames, frame_state, check_fresh_frames,
                                   render_frames, collect_inputs)
import argparse
parser=argparse.ArgumentParser(description="Run independent Pass 1 tests")
parser.add_argument("--resume", help="Existing run directory name under runs/")
parser.add_argument("--rerun", action="append", default=[], help="Test ID to rerun when resuming; repeat as needed")
args=parser.parse_args()
runs=ROOT/"runs";runs.mkdir(exist_ok=True)
RUN=runs/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
if RUN.parent.resolve()!=runs.resolve(): raise SystemExit("Invalid run directory")
prior_dir = (runs / args.resume).resolve() if args.resume else None
if prior_dir and (prior_dir.parent != runs.resolve() or not (prior_dir/"results.json").is_file()): raise SystemExit("Invalid or missing prior run")
RUN.mkdir(parents=True,exist_ok=False)
for sub in ("logs","videos","images"): (RUN/sub).mkdir(exist_ok=True)
lock=runs/"pass1-runner.lock"
if lock.exists():
    if not args.resume: raise SystemExit("Runner lock exists. Inspect it before resuming.")
    import psutil
    old=lock.read_text().splitlines()
    if len(old)<2 or Path(old[1]).resolve()!=prior_dir:
        raise SystemExit("Lock belongs to a different run")
    pid=int(old[0])
    if psutil.pid_exists(pid):
        try:
            cmd=psutil.Process(pid).cmdline()
        except psutil.AccessDenied:
            raise SystemExit("Cannot verify old runner state")
        if any("run_pass1.py" in x for x in cmd):
            raise SystemExit("The previous runner is still active")
    lock.unlink()
lockfd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
os.write(lockfd,(str(os.getpid())+"\n"+str(RUN)).encode());os.close(lockfd)
records=[]
prior_records={}
started_at=time.time()
if args.resume:
    prior=json.loads((prior_dir/"results.json").read_text(encoding="utf-8"))
    if prior.get("schema") != SCHEMA:
        print("Prior schema cannot establish provenance; all tests will rerun.", flush=True)
    else:
        prior_records={r["id"]:r for r in prior["results"] if "id" in r}
    (RUN/"prior-results.json").write_text(json.dumps(prior,indent=2),encoding="utf-8")
MIN_FREE = 25 * 1024**3

def save():
    (RUN / "results.json").write_text(json.dumps({
        "schema": SCHEMA, "run_dir": str(RUN), "started": datetime.fromtimestamp(started_at).isoformat(),
        "results": records}, indent=2), encoding="utf-8")

def check_disk():
    free = shutil.disk_usage(ROOT).free
    if free < MIN_FREE:
        raise RuntimeError(f"Disk reserve breached: {free / 1024**3:.1f} GiB free; require 25 GiB")

def env_for(profile=None, utf8=False):
    e = os.environ.copy()
    if utf8:
        e["PYTHONUTF8"] = "1"
    if profile:
        base = Path(os.environ.get("PASS1_PROFILE_ROOT", ROOT / "software" / "profiles")) / profile
        e["BLENDER_USER_RESOURCES"] = str(base)
        e["BLENDER_USER_CONFIG"] = str(base / "config")
        e["BLENDER_USER_SCRIPTS"] = str(base / "scripts")
        e["BLENDER_USER_EXTENSIONS"] = str(base / "extensions")
        e["BLENDER_USER_DATAFILES"] = str(base / "datafiles")
    return e

def step(name, cmd, *, cwd=None, env=None, timeout=300, outputs=(), inputs=(), validate=None):
    for previous in records:
        if previous["id"]==name and previous.get("status")=="passed":
            return previous
    check_disk()
    effective_env=env or os.environ.copy()
    workdir=Path(cwd or ROOT)
    profile=effective_env.get("BLENDER_USER_RESOURCES")
    frames=render_frames(ROOT,name)
    outputs=tuple(dict.fromkeys([*outputs,*frames]))
    input_record,inputs_complete=collect_inputs(ROOT,name,workdir,profile,inputs)
    fp=fingerprint(cmd,workdir,effective_env,input_record,outputs)
    old=prior_records.get(name)
    can_reuse,why=reusable(old,fp) if name not in args.rerun else (False,"explicit force rerun")
    if not inputs_complete:
        can_reuse,why=False,"declared inputs could not be verified"
    if can_reuse:
        try:
            validation=validate() if validate else old.get("validation")
        except Exception as exc:
            can_reuse=False
            why="validation failed: "+str(exc)
    if can_reuse:
        rec=dict(old, reuse_decision=why, reused_from=str(prior_dir), validation=validation)
        records.append(rec);save()
        return rec
    log = RUN / "logs" / (name + ".log")
    rec = {"id":name, "status":"running", "command":[str(x) for x in cmd],
           "log":str(log), "expected_outputs":[str(x) for x in outputs],
           "fingerprint":fp,"reuse_decision":why}
    records.append(rec); save()
    previous_frames=frame_state(frames)
    started = time.time()
    try:
        if not Path(cmd[0]).exists() and shutil.which(str(cmd[0])) is None:
            raise FileNotFoundError(f"Executable not found: {cmd[0]}")
        with log.open("wb") as stream:
            proc = subprocess.Popen([str(x) for x in cmd], cwd=str(cwd or ROOT),
                env=env or os.environ.copy(), stdout=stream, stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                code = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
                proc.wait(timeout=20)
                rec.update(status="timeout", error=f"Exceeded {timeout}s; terminated this test's process tree")
                return rec
        rec["exit_code"] = code
        rec["status"] = "passed" if code == 0 else "failed"
        for path in map(Path, outputs):
            if not path.exists() or (path.is_file() and (path.stat().st_size == 0 or path.stat().st_mtime < started - 3)):
                rec["status"] = "failed"
                rec.setdefault("errors", []).append("Missing, empty or stale output: " + str(path))
        if code == 0 and frames:
            try: rec["frame_validation"]=check_fresh_frames(previous_frames,frames)
            except ValueError as exc:
                rec["status"]="failed"
                rec.setdefault("errors",[]).append(str(exc))
        if code == 0 and validate:
            try: rec["validation"] = validate()
            except Exception as exc:
                rec["status"] = "failed"
                rec.setdefault("errors", []).append("Validation: " + str(exc))
    except Exception as exc:
        rec.update(status="failed", error=str(exc))
        with log.open("a", encoding="utf-8") as f: f.write(traceback.format_exc())
    finally:
        rec["elapsed_s"] = round(time.time()-started, 3)
        if log.is_file(): rec["log_sha256"]=digest_file(log)
        rec["output_hashes"]=inventory(map(Path,outputs))
        save()
    return rec

def science_json():
    data=json.loads((ROOT/"reports"/"science-test-results.json").read_text())
    bad=[k for k,v in data.items() if v.get("status") != "passed"]
    if bad: raise ValueError("Individual tests failed: " + ", ".join(bad))
    return {"subtests":list(data)}

def images(folder, expected):
    from PIL import Image, ImageChops
    paths=[folder/f"frame_{i:04d}.png" for i in range(1,expected+1)]
    for p in paths:
        if not p.exists() or p.stat().st_size == 0: raise ValueError("Missing image: "+str(p))
        with Image.open(p) as im: im.verify()
    with Image.open(paths[0]) as first, Image.open(paths[-1]) as last:
        bbox=ImageChops.difference(first.convert("RGB"),last.convert("RGB")).getbbox()
    if not bbox: raise ValueError("First and last frames are identical")
    return {"frames":len(paths),"first_last_difference_bbox":bbox,
            "note":"Pixel change does not establish physical correctness or visual quality."}

def encode(name, folder, count, fps=24):
    if not FFMPEG or not FFPROBE:
        records.append({"id":name+"_encode","status":"blocked","error":"ffmpeg/ffprobe unavailable"});save();return
    output=RUN/"videos"/(name+".mp4")
    r=step(name+"_encode",[FFMPEG,"-v","error","-y","-framerate",str(fps),"-i",folder/"frame_%04d.png",
           "-frames:v",str(count),"-c:v","libx264","-pix_fmt","yuv420p","-an",output],outputs=[output],
           inputs=expected_frames(folder,count),timeout=120)
    if r["status"]!="passed": return
    probe=step(name+"_probe",[FFPROBE,"-v","error","-select_streams","v:0","-show_entries",
         "stream=codec_name,width,height,avg_frame_rate,nb_frames","-of","json",output],inputs=[output],timeout=30)
    if probe["status"]=="passed":
        try:
            j=json.loads(Path(probe["log"]).read_text(encoding="utf-8-sig"))
            stream=j["streams"][0]
            if int(stream["nb_frames"]) != count or stream["avg_frame_rate"] != f"{fps}/1":
                raise ValueError(str(stream))
            probe["validation"]=stream
        except Exception as exc: probe.update(status="failed",error=str(exc))
        save()
    step(name+"_decode",[FFMPEG,"-v","error","-i",output,"-f","null","-"],inputs=[output],timeout=120)

def blender(name, script, profile="molecularnodes", outputs=(), timeout=300):
    return step(name,[BLENDER,"-b","--python-exit-code","1","--python",TESTS/script],
                env=env_for(profile),outputs=outputs,timeout=timeout)

def python(name, envname, script, outputs=(), timeout=300, utf8=False, validate=None):
    return step(name,[PY/envname/"Scripts"/"python.exe",TESTS/script],
                env=env_for(utf8=utf8),outputs=outputs,timeout=timeout,validate=validate)

try:
    # Verify the evidence machinery before running expensive tool tests.
    step("evidence_regressions", [sys.executable,"-B","-m","unittest","discover","-s",TESTS,
                                  "-p","test_pass1_evidence.py","-v"], timeout=180)
    # Pure science tests first; failures don't abort independent cases.
    python("science_trajectory_alignment","science","science_independent.py",
           [ROOT/"reports"/"science-test-results.json"],validate=science_json)
    python("biopython_and_adk_morph","science","structure_morph.py",
           [ROOT/"reports"/"structure-morph-result.json",ROOT/"assets"/"adk_ca_morph_24.pdb"])
    python("adk_bond_screen","science","adk_heavy_atom_metrics.py",
           [ROOT/"reports"/"adk_heavy_atom_metrics.json"])
    python("prody_modes","prody","prody_test.py",
           [ROOT/"reports"/"prody-result.json",ROOT/"reports"/"prody_mode1.npy"])
    python("molviewspec_serialization","molviewspec","molviewspec_test.py",
           [ROOT/"assets"/"1ubq_molviewspec.mvsj"])
    python("openmm_cpu","openmm","openmm_independent.py",[ROOT/"reports"/"openmm-test.json"])
    python("openmm_cuda_ubiquitin","openmm-cuda","openmm_ubiquitin.py",
           [ROOT/"reports"/"openmm-ubiquitin.json",ROOT/"assets"/"1ubq_openmm_short.dcd"])
    cuda_py=PY/"openmm-cuda"/"Scripts"/"python.exe"
    step("openmm_platform_check",[cuda_py,"-m","openmm.testInstallation"],timeout=180)

    # Blender scripts use separate profiles; render jobs are strictly serial.
    r=blender("blender_workbench","workbench_rotation.py",
              outputs=[ROOT/"tests"/"workbench_rotation.blend"],timeout=180)
    if r["status"]=="passed":
        try: r["validation"]=images(ROOT/"renders"/"workbench",24);encode("workbench",ROOT/"renders"/"workbench",24)
        except Exception as e: r.update(status="failed",error=str(e));save()
    r=blender("mechanical_repeating_cycle","mechanical_cycle.py",outputs=[ROOT/"tests"/"mechanical_cycle.blend"])
    if r["status"]=="passed":
        try: r["validation"]=images(ROOT/"renders"/"mechanical_cycle",96);encode("mechanical_cycle",ROOT/"renders"/"mechanical_cycle",96)
        except Exception as e: r.update(status="failed",error=str(e));save()
    r=blender("nodebpy_databpy","nodebpy_databpy.py",outputs=[ROOT/"tests"/"nodebpy_databpy.blend"])
    if r["status"]=="passed":
        r=blender("nodebpy_databpy_reopen_animation","nodebpy_animated.py",outputs=[ROOT/"tests"/"nodebpy_animated.blend"])
        if r["status"]=="passed":
            try: r["validation"]=images(ROOT/"renders"/"nodebpy_animation",24);encode("nodebpy_animation",ROOT/"renders"/"nodebpy_animation",24)
            except Exception as e: r.update(status="failed",error=str(e));save()
    blender("molecular_nodes_ubiquitin","molecularnodes_test.py",
            outputs=[ROOT/"renders"/"molecularnodes-ubiquitin.png",ROOT/"tests"/"molecularnodes_ubiquitin.blend"])
    blender("molecular_nodes_mmcif","molecularnodes_mmcif.py",
            outputs=[ROOT/"renders"/"molecularnodes-ubiquitin-cif.png",ROOT/"tests"/"molecularnodes_ubiquitin_cif.blend"])
    r=blender("proteinblender_morphsets","proteinblender_morphset.py","proteinblender",outputs=[ROOT/"tests"/"proteinblender_morphset.blend"])
    if r["status"]=="passed":
        r=blender("proteinblender_morphset_render","proteinblender_morphset_render.py","proteinblender",outputs=[ROOT/"tests"/"proteinblender_morphset_render.blend"])
        if r["status"]=="passed":
            try: r["validation"]=images(ROOT/"renders"/"proteinblender_morphset",24);encode("proteinblender_morphset",ROOT/"renders"/"proteinblender_morphset",24)
            except Exception as e: r.update(status="failed",error=str(e));save()
    r=blender("adk_molecular_motion","adk_morph_mn.py",outputs=[ROOT/"tests"/"adk_morph_mn.blend"])
    if r["status"]=="passed":
        try: r["validation"]=images(ROOT/"renders"/"adk_morph",24);encode("adk_morph",ROOT/"renders"/"adk_morph",24)
        except Exception as e: r.update(status="failed",error=str(e));save()
    r=blender("openmm_trajectory_playback","openmm_trajectory_mn.py",outputs=[ROOT/"tests"/"openmm_trajectory_mn.blend"])
    if r["status"]=="passed":
        try: r["validation"]=images(ROOT/"renders"/"openmm_trajectory",10);encode("openmm_trajectory",ROOT/"renders"/"openmm_trajectory",10)
        except Exception as e: r.update(status="failed",error=str(e));save()
    r=blender("proteinblender_domain","proteinblender_domain.py","proteinblender",
              outputs=[ROOT/"tests"/"proteinblender_domain.blend"])
    if r["status"]=="passed":
        r=blender("proteinblender_domain_render","proteinblender_domain_render.py","proteinblender",
                  outputs=[ROOT/"tests"/"proteinblender_domain_render.blend"])
        if r["status"]=="passed":
            try: r["validation"]=images(ROOT/"renders"/"proteinblender_domain",24);encode("proteinblender_domain",ROOT/"renders"/"proteinblender_domain",24)
            except Exception as e: r.update(status="failed",error=str(e));save()
    blender("gala_scene","gala_test.py","gala",
            outputs=[ROOT/"renders"/"gala_ubiquitin.png",ROOT/"tests"/"gala_ubiquitin.blend"])
    r=python("proteinmotion","proteinmotion","proteinmotion_test.py",
             [ROOT/"renders"/"proteinmotion.mp4"],timeout=240,utf8=True)
    if r["status"]=="passed":
        shutil.copy2(ROOT/"renders"/"proteinmotion.mp4",RUN/"videos"/"proteinmotion.mp4")
        step("proteinmotion_decode",[FFMPEG,"-v","error","-i",RUN/"videos"/"proteinmotion.mp4","-f","null","-"],timeout=120)
    r=python("proteinmotion_conformational_motion","proteinmotion","proteinmotion_morph.py",
             [ROOT/"renders"/"proteinmotion_morph.mp4"],timeout=240,utf8=True)
    if r["status"]=="passed":
        shutil.copy2(ROOT/"renders"/"proteinmotion_morph.mp4",RUN/"videos"/"proteinmotion_morph.mp4")
        step("proteinmotion_morph_decode",[FFMPEG,"-v","error","-i",RUN/"videos"/"proteinmotion_morph.mp4","-f","null","-"],timeout=120)
    r=blender("render_benchmark","renderer_benchmark.py",
            outputs=[ROOT/"benchmarks"/"renderer-results.json"],timeout=300)
    if r["status"]=="passed":
        try:
            data=json.loads((ROOT/"benchmarks"/"renderer-results.json").read_text())
            bad={k:v for k,v in data["results"].items() if "error" in v}
            if bad or len(data["results"]) != 3: raise ValueError(f"Renderer errors: {bad}")
            r["validation"]={"engines":list(data["results"]), "devices":data["devices"]}
        except Exception as exc: r.update(status="failed",error=str(exc))
        save()
    r=blender("molecular_benchmark","molecular_benchmark.py",outputs=[ROOT/"benchmarks"/"molecular-benchmark.json"],timeout=600)
    if r["status"]=="passed":
        data=json.loads((ROOT/"benchmarks"/"molecular-benchmark.json").read_text())
        if any("error" in v for v in data["engines"].values()): r.update(status="failed",error=str(data["engines"]))
        else: r["validation"]={"engines":list(data["engines"]), "observed_peak_gpu_mib":data["peak_gpu_used_mib_observed"]}
        save()
    # Comparable benchmark image sequences also supply review videos.
    if r["status"]=="passed":
        for name,folder in [("benchmark_workbench","BLENDER_WORKBENCH"),("benchmark_eevee","BLENDER_EEVEE")]:
            try:
                images(ROOT/"renders"/"molecular_benchmark"/folder,48)
                encode(name,ROOT/"renders"/"molecular_benchmark"/folder,48)
            except Exception as exc:
                records.append({"id":name,"status":"failed","error":str(exc)})
    from pass1_extended import run_extended
    try:
        run_extended(ROOT,RUN,step,blender,python,images,encode)
    except Exception as exc:
        records.append({"id":"extended_harness","status":"failed","error":str(exc),
                        "traceback":traceback.format_exc()})
    for name in ("molecularnodes-ubiquitin.png","gala_ubiquitin.png","gala_annotated.png","chimerax-aligned.png"):
        f=ROOT/"renders"/name
        if f.exists(): shutil.copy2(f,RUN/"images"/name)
    for folder in ("reports","benchmarks"):
        dest=RUN/folder;dest.mkdir(exist_ok=True)
        for f in (ROOT/folder).glob("*.json"):shutil.copy2(f,dest/f.name)
    records.append({"id":"human_visual_approval","status":"not_verified",
        "reason":"Human approval remains separate from automated checks and assistant inspection. See PASS1_FINAL_REVIEW.md."})
    save()

finally:
    save()
    lines=["# Pass 1 automated run", "", f"Run: {RUN}", "",
           "Automated outcomes only. Successful execution is not visual or scientific approval.",
           "Unverified technical cases require resolution. Human visual approval is recorded separately.", "",
           "| Test | Status | Notes |", "|---|---|---|"]
    for r in records:
        reason=r.get("error",r.get("reason","; ".join(r.get("errors",[]))))
        lines.append("| "+r["id"]+" | "+r["status"]+" | "+str(reason).replace("|","/").replace("\n"," ")+" |")
    lines += ["", "Videos: videos/; test logs: logs/; machine-readable evidence: results.json.",
              "Human visual approval is recorded separately from execution and assistant inspection.",
              "No Pass 2 integration was run."]
    (RUN/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    try: lock.unlink()
    except OSError: pass
print("RUN_DIR",RUN,flush=True)
print("SUMMARY",json.dumps({s:sum(r["status"]==s for r in records) for s in set(r["status"] for r in records)}))
raise SystemExit(1 if any(r["status"] in ("failed","timeout","blocked") for r in records) else 0)
