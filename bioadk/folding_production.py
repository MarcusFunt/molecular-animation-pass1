"""Build and resume the production look for the Chignolin folding shot."""

import argparse
import json
from pathlib import Path
import subprocess

from .color_check import compare
from .contracts import canonical_hash
from .media import encode_review
from .rendering import render_sequence, validate_profile
from .worker import atomic_json, run_worker, sha256_file


def build(source, prepared, output, blender):
    source,prepared,output,blender = (Path(p).resolve() for p in (source,prepared,output,blender))
    script = Path(__file__).with_name("folding_look_worker.py").resolve()
    identity = canonical_hash({"source":sha256_file(source),"prepared":sha256_file(prepared),
                               "worker":sha256_file(script),"blender":sha256_file(blender)})
    folder = output/identity
    scene,record = folder/"scene.blend",folder/"build.json"
    if record.is_file():
        old = json.loads(record.read_text(encoding="utf-8"))
        if old["identity"]==identity and scene.is_file() and sha256_file(scene)==old["scene_sha256"]:
            return folder
        raise ValueError("cached folding production scene is corrupt")
    if folder.exists():
        raise ValueError("incomplete folding production build; inspect it or choose a new output")
    folder.mkdir(parents=True)
    manifest = folder/"look-manifest.json"
    atomic_json(manifest,{"source":str(source),"source_sha256":sha256_file(source),"destination":str(scene)})
    command = [str(blender),"--background","--factory-startup","--threads","8","--python-exit-code","1",
               "--python",str(script),"--",str(manifest)]
    result = subprocess.run(command,capture_output=True,text=True,errors="replace",timeout=300)
    (folder/"build.log").write_text(result.stdout+"\n"+result.stderr,encoding="utf-8")
    if result.returncode or not scene.is_file():
        raise RuntimeError("folding look build failed; inspect build.log")
    inspect_manifest = folder/"inspect-manifest.json"
    atomic_json(inspect_manifest,{"schema_version":1,"prepared_path":str(prepared),
        "prepared_sha256":sha256_file(prepared),"scene_path":str(scene),"scene_sha256":sha256_file(scene),
        "frames":[1,120,240],"tolerance_scene_units":0.00001})
    request = {"schema_version":1,"job_id":"folding-inspect-"+identity[:12],"operation":"inspect",
        "input_manifest":str(inspect_manifest),"output_dir":str(folder),
        "required_artifacts":["inspection.json"],"profile_id":"native-review-1"}
    run_worker(request,blender,timeout=300)
    atomic_json(record,{"schema_version":1,"identity":identity,"scene_sha256":sha256_file(scene),
                        "prepared_sha256":sha256_file(prepared),"worker_sha256":sha256_file(script)})
    return folder


def render(source, prepared, output, blender, ffmpeg, ffprobe, profile, *, build_only=False,
           timeout=7200,max_output_gib=20,min_free_gib=2,min_free_vram_mib=512,
           min_free_ram_mib=512,min_runtime_vram_mib=128):
    profile = validate_profile(profile)
    folder = build(source,prepared,output,blender)
    if build_only:
        return folder
    data = json.loads(Path(prepared).read_text(encoding="utf-8"))
    frames = list(range(1,len(data["coordinates"])+1))
    from .rendering import render_identity
    identity = render_identity(folder/"scene.blend",profile,blender)
    # Keep worker request paths below the Windows path limit. Checkpoints
    # still validate the complete identity.
    target = Path(output).resolve()/("render-"+identity[:12])
    target.mkdir(exist_ok=True)
    result = render_sequence(folder/"scene.blend",target/"frames",frames,profile,blender,
                             "native-review-1",timeout=timeout,max_output_gib=max_output_gib,
                             min_free_gib=min_free_gib,min_free_vram_mib=min_free_vram_mib,
                             min_free_ram_mib=min_free_ram_mib,min_runtime_vram_mib=min_runtime_vram_mib)
    video_path = target/"review.mp4"
    if video_path.exists():
        video = json.loads((target/"media-validation.json").read_text(encoding="utf-8"))
        if sha256_file(video_path)!=video["sha256"]:
            raise ValueError("cached folding video hash mismatch")
    else:
        video = encode_review(target/"frames",video_path,frames=frames,identity=identity,
            width=profile["width"],height=profile["height"],fps=profile["fps"],ffmpeg=ffmpeg,ffprobe=ffprobe)
        atomic_json(target/"media-validation.json",video)
    color = compare(target/"frames"/f"frame_{frames[len(frames)//2]:04d}.png",video_path,ffmpeg,
                    index=len(frames)//2,width=profile["width"],height=profile["height"])
    atomic_json(target/"color-validation.json",color)
    if not color["screen_passed"]:
        raise ValueError("folding display color failed the screen")
    from .production import contact_sheet
    contact_sheet(target/"frames",target/"contact-sheet.png",frames,ffmpeg)
    atomic_json(target/"run.json",{"schema_version":1,"scene_sha256":sha256_file(folder/"scene.blend"),
        "prepared_sha256":sha256_file(prepared),"video_sha256":video["sha256"],"profile":profile,
        "render":result,"frame_count":len(frames),"scientific_review":"unreviewed","visual_review":"unreviewed"})
    return target


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source","prepared","output","blender","ffmpeg","ffprobe"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--profile",choices=["visual","candidate","target"],default="candidate")
    p.add_argument("--build-only",action="store_true")
    p.add_argument("--timeout",type=int,default=7200)
    p.add_argument("--max-output-gib",type=float,default=20)
    p.add_argument("--min-free-gib",type=float,default=2)
    p.add_argument("--min-free-vram-mib",type=int,default=512)
    p.add_argument("--min-free-ram-mib",type=int,default=512)
    p.add_argument("--min-runtime-vram-mib",type=int,default=128)
    a = p.parse_args(argv)
    profiles = json.loads((Path(__file__).resolve().parents[1]/"manifests/pass2-render-profiles.json")
                          .read_text(encoding="utf-8"))["profiles"]
    print(render(a.source,a.prepared,a.output,a.blender,a.ffmpeg,a.ffprobe,profiles[a.profile],
                 build_only=a.build_only,timeout=a.timeout,max_output_gib=a.max_output_gib,
                 min_free_gib=a.min_free_gib,min_free_vram_mib=a.min_free_vram_mib,
                 min_free_ram_mib=a.min_free_ram_mib,min_runtime_vram_mib=a.min_runtime_vram_mib))


if __name__=="__main__":
    main()
