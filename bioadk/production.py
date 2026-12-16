"""Build and render prepared shots with content addressed stages and reviews."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time
import uuid

from .contracts import canonical_hash, validate
from .color_check import compare as compare_color
from .media import encode_review
from .rendering import render_directory, render_identity, render_sequence
from .worker import atomic_json, run_worker, sha256_file


SHOT_IDS = ("myosin-v","myosin-ii","atp-synthase","transcription","translation","mitochondria")


def build_shot(prepared, output, blender):
    prepared, output, blender = Path(prepared).resolve(), Path(output).resolve(), Path(blender).resolve()
    spec_path = prepared/"scene-spec.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    report = json.loads((prepared/"preparation-report.json").read_text(encoding="utf-8"))
    spec_hash = sha256_file(spec_path)
    if report["scene_spec_sha256"] != spec_hash or report["shot_id"] != spec["id"]:
        raise ValueError("prepared scene and report do not match")
    root = Path(__file__).parent
    identity = canonical_hash({"spec":spec_hash,"blender":sha256_file(blender),
        "worker":sha256_file(root/"blender_worker.py"),"motion":sha256_file(root/"motion.py"),
        "protocol":sha256_file(root/"worker.py")})
    folder = output/"builds"/identity
    marker = folder/"build-record.json"
    if marker.is_file():
        old = json.loads(marker.read_text(encoding="utf-8"))
        if (old["identity"] == identity and (folder/"scene.blend").is_file()
                and sha256_file(folder/"scene.blend") == old["scene_sha256"]):
            return folder, old
        raise ValueError("cached scene failed validation; preserve it and choose a new output directory")
    if folder.exists():
        raise ValueError(f"incomplete build at {folder}; inspect it before choosing a new output directory")
    folder.mkdir(parents=True)
    manifest = folder/"build-manifest.json"
    atomic_json(manifest,{"schema_version":1,"scene_spec_path":str(spec_path),"scene_spec_sha256":spec_hash})
    request = {"schema_version":1,"job_id":"build-"+uuid.uuid4().hex,"operation":"build_shot",
        "input_manifest":str(manifest),"output_dir":str(folder),
        "required_artifacts":["scene.blend","scene-inventory.json","controller-evaluation.json"],
        "profile_id":"native-review-1"}
    started = time.monotonic()
    result = run_worker(request,blender,timeout=900)
    record = {"schema_version":1,"identity":identity,"shot_id":spec["id"],"scene_spec_sha256":spec_hash,
        "scene_sha256":sha256_file(folder/"scene.blend"),"runtime":result["runtime"],
        "elapsed_seconds":time.monotonic()-started}
    atomic_json(marker,record)
    return folder, record


def contact_sheet(frames_dir, output, frames, ffmpeg):
    selected = sorted({frames[round((len(frames)-1)*i/5)] for i in range(6)})
    indices = [f-frames[0] for f in selected]
    selection = "+".join(f"eq(n\\,{n})" for n in indices)
    command = [str(ffmpeg),"-hide_banner","-loglevel","error","-y","-framerate","24",
        "-start_number",str(frames[0]),"-i",str(Path(frames_dir)/"frame_%04d.png"),
        "-vf",f"select={selection},scale=320:-1,tile=3x2","-frames:v","1",str(output)]
    result = subprocess.run(command,capture_output=True,text=True,errors="replace",timeout=180)
    if result.returncode or not Path(output).is_file():
        raise RuntimeError(f"contact sheet failed: {result.stderr[-2000:]}")
    return selected


def inspect_built_scene(folder, prepared, blender):
    folder, prepared = Path(folder).resolve(), Path(prepared).resolve()
    script = Path(__file__).with_name("inspect_scene.py").resolve()
    scene, spec = folder/"scene.blend", prepared/"scene-spec.json"
    identity = canonical_hash({"scene":sha256_file(scene),"spec":sha256_file(spec),
                               "inspector":sha256_file(script),"motion":sha256_file(script.with_name("motion.py"))})
    report = folder/("inspection-"+identity+".json")
    if report.is_file() and json.loads(report.read_text(encoding="utf-8")).get("passed"):
        return report
    manifest = folder/("inspect-manifest-"+identity+".json")
    atomic_json(manifest,{"scene_path":str(scene),"scene_sha256":sha256_file(scene),
        "spec_path":str(spec),"spec_sha256":sha256_file(spec),"output_path":str(report)})
    command = [str(blender),"--background","--factory-startup","--threads","8","--python-exit-code","1",
               "--python",str(script),"--",str(manifest)]
    result = subprocess.run(command,capture_output=True,text=True,errors="replace",timeout=300)
    (folder/("inspect-"+identity+".log")).write_text(result.stdout+"\n"+result.stderr,encoding="utf-8")
    if result.returncode or not report.is_file() or not json.loads(report.read_text(encoding="utf-8"))["passed"]:
        raise RuntimeError(f"saved scene inspection failed: {folder}")
    return report


def run_shot(prepared, output, *, blender, ffmpeg, ffprobe, profile, timeout=3600, build_only=False,
             max_output_gib=20, min_free_gib=2, min_free_vram_mib=512,
             min_free_ram_mib=512, min_runtime_vram_mib=128):
    prepared, output = Path(prepared).resolve(), Path(output).resolve()
    spec = json.loads((prepared/"scene-spec.json").read_text(encoding="utf-8"))
    output.mkdir(parents=True,exist_ok=True)
    folder, build = build_shot(prepared,output,blender)
    inspection = inspect_built_scene(folder,prepared,blender)
    if build_only:
        return {"shot_id":spec["id"],"build_dir":str(folder),"build":build,"inspection":str(inspection)}
    frames = list(range(spec["frame_start"],spec["frame_end"]+1))
    identity = render_identity(folder/"scene.blend",profile,blender)
    render_dir = render_directory(output/"renders",identity)
    frame_dir = render_dir/"frames"
    render_dir.mkdir(parents=True,exist_ok=True)
    started = time.monotonic()
    render = render_sequence(folder/"scene.blend",frame_dir,frames,profile,blender,"native-review-1",timeout=timeout,
        max_output_gib=max_output_gib,min_free_gib=min_free_gib,min_free_vram_mib=min_free_vram_mib,
        min_free_ram_mib=min_free_ram_mib,min_runtime_vram_mib=min_runtime_vram_mib)
    video_path = render_dir/"review.mp4"
    if not video_path.exists():
        video = encode_review(frame_dir,video_path,frames=frames,identity=identity,
            width=profile["width"],height=profile["height"],fps=profile["fps"],ffmpeg=ffmpeg,ffprobe=ffprobe)
        atomic_json(render_dir/"media-validation.json",video)
    else:
        video = json.loads((render_dir/"media-validation.json").read_text(encoding="utf-8"))
        if sha256_file(video_path) != video["sha256"]:
            raise ValueError("cached video hash mismatch")
    color_report = render_dir/"color-validation.json"
    if video.get("color",{}).get("space") == "bt709" and not color_report.exists():
        index = len(frames)//2
        comparison = compare_color(frame_dir/f"frame_{frames[index]:04d}.png",video_path,ffmpeg,
            index=index,width=profile["width"],height=profile["height"])
        atomic_json(color_report,comparison)
        if not comparison["screen_passed"]:
            raise RuntimeError(f"decoded display color failed the screen: {color_report}")
    if color_report.exists() and not json.loads(color_report.read_text(encoding="utf-8"))["screen_passed"]:
        raise RuntimeError(f"cached display color failed the screen: {color_report}")
    sheet = render_dir/"contact-sheet.png"
    if not sheet.exists():
        selected = contact_sheet(frame_dir,sheet,frames,ffmpeg)
    else:
        selected = sorted({frames[round((len(frames)-1)*i/5)] for i in range(6)})
    created = datetime.now(timezone.utc).isoformat()
    science = {"schema_version":1,"id":spec["id"]+"-scientific-review","review_type":"scientific",
        "reviewer":"unassigned","artifact_hash":build["scene_spec_sha256"],"decision":"unreviewed",
        "observations":spec["claims"],"unresolved_issues":["Independent scientific review is required."],
        "created_at":created}
    visual = {"schema_version":1,"id":spec["id"]+"-visual-review","review_type":"visual",
        "reviewer":"unassigned","artifact_hash":video["sha256"],"decision":"unreviewed",
        "observations":["Contact sheet and decoded review video are available."],
        "unresolved_issues":["Playback and visual approval are required."],"created_at":created}
    for kind, record in (("scientific",science),("visual",visual)):
        validate("review",record)
        path = render_dir/(kind+"-review.json")
        if not path.exists():
            atomic_json(path,record)
    result = {"schema_version":1,"shot_id":spec["id"],"build_dir":str(folder),"render_dir":str(render_dir),
        "scene_sha256":build["scene_sha256"],"scene_spec_sha256":build["scene_spec_sha256"],
        "inspection_sha256":sha256_file(inspection),
        "color_validation":str(color_report) if color_report.exists() else None,
        "video_sha256":video["sha256"],"contact_sheet_sha256":sha256_file(sheet),"sample_frames":selected,
        "profile":profile,"render":render,"elapsed_seconds":time.monotonic()-started,
        "scientific_review":"unreviewed","visual_review":"unreviewed"}
    atomic_json(render_dir/"run.json",result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--shot",choices=["all",*SHOT_IDS],default="all")
    parser.add_argument("--blender",required=True)
    parser.add_argument("--ffmpeg",required=True)
    parser.add_argument("--ffprobe",required=True)
    parser.add_argument("--width",type=int,default=640)
    parser.add_argument("--height",type=int,default=360)
    parser.add_argument("--engine",choices=["BLENDER_WORKBENCH","BLENDER_EEVEE_NEXT","CYCLES"],default="BLENDER_WORKBENCH")
    parser.add_argument("--samples",type=int,default=16)
    parser.add_argument("--device",choices=["CPU","OPTIX","AUTO"],default=None)
    parser.add_argument("--master-exr",action="store_true")
    parser.add_argument("--timeout",type=int,default=3600)
    parser.add_argument("--max-output-gib",type=float,default=20)
    parser.add_argument("--min-free-gib",type=float,default=2)
    parser.add_argument("--min-free-vram-mib",type=int,default=512)
    parser.add_argument("--min-free-ram-mib",type=int,default=512)
    parser.add_argument("--min-runtime-vram-mib",type=int,default=128)
    parser.add_argument("--build-only",action="store_true")
    args = parser.parse_args(argv)
    profile = {"engine":args.engine,"width":args.width,"height":args.height,"fps":24}
    if args.engine != "BLENDER_WORKBENCH":
        device = args.device or ("CPU" if args.engine == "CYCLES" else "AUTO")
        profile.update(samples=args.samples,device=device,master_exr=args.master_exr)
    elif args.master_exr or args.device is not None:
        parser.error("EXR masters and device selection require EEVEE or Cycles")
    results = {}
    for shot in (SHOT_IDS if args.shot == "all" else (args.shot,)):
        print("Processing",shot,flush=True)
        results[shot] = run_shot(Path(args.prepared)/shot,Path(args.output)/shot,blender=args.blender,
            ffmpeg=args.ffmpeg,ffprobe=args.ffprobe,profile=profile,timeout=args.timeout,build_only=args.build_only,
            max_output_gib=args.max_output_gib,min_free_gib=args.min_free_gib,min_free_vram_mib=args.min_free_vram_mib,
            min_free_ram_mib=args.min_free_ram_mib,min_runtime_vram_mib=args.min_runtime_vram_mib)
        print("Completed",shot,flush=True)
    print(json.dumps(results,indent=2))


if __name__ == "__main__":
    main()
