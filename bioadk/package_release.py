"""Package verified Pass 2 scenes, previews, production videos and master indexes."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

from .contracts import validate
from .production import SHOT_IDS
from .rendering import validate_exr
from .worker import atomic_json, sha256_file

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def copy_checked(source, destination, expected=None):
    source, destination = Path(source), Path(destination)
    digest = sha256_file(source)
    if expected and digest != expected:
        raise ValueError(f"source hash mismatch: {source}")
    if destination.exists():
        if sha256_file(destination) != digest:
            raise ValueError(f"refusing to overwrite an edited artifact: {destination}")
        return
    destination.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source,destination)


def json_once(path, data, *, review=False):
    path = Path(path)
    if path.exists():
        old = read(path)
        if (review and old.get("artifact_hash")==data["artifact_hash"]) or old==data:
            return
        raise ValueError(f"refusing to overwrite an edited record: {path}")
    atomic_json(path,data)


def review(folder, shot, kind, digest, observations):
    record = {"schema_version":1,"id":shot+"-"+kind+"-review","review_type":kind,
        "reviewer":"Codex preliminary review of sampled imagery and scientific checks",
        "artifact_hash":digest,"decision":"needs work","observations":observations,
        "unresolved_issues":["Independent human "+kind+" review and owner acceptance remain pending."],
        "created_at":datetime.now(timezone.utc).isoformat()}
    validate("review",record)
    json_once(folder/(kind+"-review.json"),record,review=True)


def find_build(shot_root, spec_hash):
    matches = []
    for path in (shot_root/"builds").glob("*/build-record.json"):
        record = read(path)
        if record["scene_spec_sha256"]==spec_hash:
            matches.append((path.parent,record))
    if len(matches)!=1:
        raise ValueError(f"expected one build for {spec_hash}, found {len(matches)}")
    return matches[0]


def find_render(shot_root, spec_hash, profile):
    matches = []
    for path in (shot_root/"renders").glob("*/run.json"):
        run = read(path)
        if run["scene_spec_sha256"]==spec_hash and run["profile"]==profile:
            matches.append((path.parent,run))
    if len(matches)!=1:
        raise ValueError(f"expected one render for {spec_hash}, found {len(matches)}")
    return matches[0]


def master_index(render_dir, run):
    frames = render_dir/"frames"
    rows = []
    for checkpoint in sorted(frames.glob("frame_*.json")):
        row = read(checkpoint)
        png = checkpoint.with_suffix(".png")
        exr = checkpoint.with_suffix(".exr")
        validate_exr(exr)
        if (row["identity"]!=run["render"]["identity"] or sha256_file(png)!=row["sha256"]
                or sha256_file(exr)!=row["master_sha256"]):
            raise ValueError(f"master checkpoint mismatch: {checkpoint}")
        rows.append({"frame":row["frame"],"display_png":png.name,"display_sha256":row["sha256"],
                     "master_exr":exr.name,"master_sha256":row["master_sha256"],"master_bytes":exr.stat().st_size})
    if [r["frame"] for r in rows] != list(range(1,run.get("frame_count",len(rows))+1)) or not rows:
        raise ValueError("master frame sequence is incomplete")
    return {"schema_version":1,"render_identity":run["render"]["identity"],"frames":rows,
        "storage_note":"Full linear EXR and display PNG frames are retained in the local render cache; regenerate with the recorded profile."}


def copy_render(folder, render_dir, run, prefix, *, masters=False, include_masters=False):
    media = read(render_dir/"media-validation.json")
    if media["sha256"]!=run["video_sha256"] or not media["decoded_without_error"]:
        raise ValueError("video validation mismatch")
    copy_checked(render_dir/"review.mp4",folder/(prefix+".mp4"),media["sha256"])
    copy_checked(render_dir/"contact-sheet.png",folder/(prefix+"-sheet.png"))
    media.pop("encode_command",None)
    json_once(folder/(prefix+"-media.json"),media)
    color = read(render_dir/"color-validation.json")
    if not color["screen_passed"] or color["video_sha256"]!=media["sha256"]:
        raise ValueError("color validation mismatch")
    json_once(folder/(prefix+"-color.json"),color)
    summary = {"schema_version":1,"scene_sha256":run["scene_sha256"],"profile":run["profile"],
        "video_sha256":media["sha256"],"render_identity":run["render"]["identity"]}
    if "resource_preflight" in run["render"]:
        summary["resources"] = {k:v for k,v in run["render"].items()
                                if k in ("resource_preflight","system_gpu_peak_used_mib","gpu_measurement","runtime_budget")}
    json_once(folder/(prefix+"-settings.json"),summary)
    if masters:
        index = master_index(render_dir,run)
        json_once(folder/"master-index.json",index)
        if include_masters:
            for frame in index["frames"]:
                copy_checked(render_dir/"frames"/frame["master_exr"],folder/"masters"/frame["master_exr"],
                             frame["master_sha256"])
            json_once(folder/"master-storage.json",{"schema_version":1,"directory":"masters",
                "storage":"Git LFS","master_index_sha256":sha256_file(folder/"master-index.json"),
                "frame_count":len(index["frames"]),"bytes":sum(f["master_bytes"] for f in index["frames"])})
        report = run["render"].get("render_report")
        if report:
            json_once(folder/"render-report.json",read(report))


def package(prepared, release, folding, folding_look, output, *, production=False,
            production_shots=(), folding_benchmark=None, include_masters=False,
            shots=SHOT_IDS, include_folding=True):
    prepared,release,folding,folding_look,output = map(Path,(prepared,release,folding,folding_look,output))
    profiles = read(ROOT/"manifests/pass2-render-profiles.json")["profiles"]
    notes = read(ROOT/"docs/pass2/REVIEW_NOTES.json")
    production_ids = set((*SHOT_IDS, "folding") if production else production_shots)
    for shot in shots:
        source, root, folder = prepared/shot, release/shot, output/shot
        spec_hash = sha256_file(source/"scene-spec.json")
        build_dir,build = find_build(root,spec_hash)
        preview_dir,preview = find_render(root,spec_hash,profiles["visual"])
        if build["scene_sha256"]!=preview["scene_sha256"]:
            raise ValueError("preview uses a different scene")
        for name in ("scene-spec.json","preparation-report.json","scientific-checks.json"):
            copy_checked(source/name,folder/name)
        copy_checked(build_dir/"scene.blend",folder/"scene.blend",build["scene_sha256"])
        for name in ("scene-inventory.json","controller-evaluation.json"):
            copy_checked(build_dir/name,folder/name)
        inspections = [p for p in build_dir.glob("inspection-*.json")
                       if read(p).get("passed") and read(p).get("scene_sha256")==build["scene_sha256"]]
        if len(inspections)!=1:
            raise ValueError("expected one successful scene inspection")
        copy_checked(inspections[0],folder/"scene-inspection.json")
        benchmarks = [p for p in (root/"renders").glob("*/benchmark.json")
                      if read(p)["scene_sha256"]==build["scene_sha256"] and read(p)["profile"]==profiles["target"]]
        if len(benchmarks)!=1:
            raise ValueError("expected one target benchmark")
        bench = read(benchmarks[0])
        bench.pop("inspection",None)
        bench.pop("render_report",None)
        json_once(folder/"target-benchmark.json",bench)
        copy_render(folder,preview_dir,preview,"preview")
        review(folder,shot,"scientific",spec_hash,notes[shot]["scientific"])
        review(folder,shot,"visual",preview["video_sha256"],notes[shot]["visual"])
        if shot in production_ids:
            render_dir,run = find_render(root,spec_hash,profiles["candidate"])
            if run["scene_sha256"]!=build["scene_sha256"]:
                raise ValueError("production uses a different scene")
            copy_render(folder,render_dir,run,"production",masters=True,include_masters=include_masters)
    if not include_folding:
        return output
    folder = output/"folding"
    look_worker_hash = sha256_file(Path(__file__).with_name("folding_look_worker.py"))
    builds = [p for p in folding_look.glob("*/build.json") if read(p).get("worker_sha256")==look_worker_hash]
    if len(builds)!=1:
        raise ValueError("expected one folding production look build")
    look = builds[0].parent
    build = read(builds[0])
    if folding_benchmark:
        bench = read(folding_benchmark)
        if bench["scene_sha256"] != build["scene_sha256"] or bench["profile"] != profiles["target"]:
            raise ValueError("folding benchmark uses a different scene or profile")
        json_once(folder/"target-benchmark.json",bench)
    for name in ("analysis.json","analysis.png","display-continuity.json","display-prepared.json",
                 "prepared.json","sources.json","shot.json"):
        copy_checked(folding/name,folder/name)
    copy_checked(look/"scene.blend",folder/"scene.blend",build["scene_sha256"])
    copy_checked(look/"inspection.json",folder/"scene-inspection.json")
    for key,prefix in (("visual","preview"),("candidate","production")):
        if key=="candidate" and "folding" not in production_ids:
            continue
        matches = [(p.parent,read(p)) for p in folding_look.glob("render-*/run.json")
                   if read(p)["profile"]==profiles[key] and read(p)["scene_sha256"]==build["scene_sha256"]]
        if len(matches)!=1:
            raise ValueError("expected one folding render")
        path,run = matches[0]
        copy_render(folder,path,run,prefix,masters=(key=="candidate"),include_masters=include_masters)
        if key=="visual":
            review(folder,"folding","scientific",build["prepared_sha256"],notes["folding"]["scientific"])
            review(folder,"folding","visual",run["video_sha256"],notes["folding"]["visual"])
    return output


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("prepared","release","folding","folding-look","output"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--production",action="store_true",help="also package full production candidates")
    p.add_argument("--production-shot",action="append",default=[],choices=(*SHOT_IDS,"folding"),
                   help="package one completed production candidate; repeat for multiple shots")
    p.add_argument("--include-masters",action="store_true",help="copy verified EXRs for Git LFS storage")
    p.add_argument("--shot",action="append",choices=SHOT_IDS,help="package selected structural shots")
    p.add_argument("--skip-folding",action="store_true",help="package structural shots only")
    p.add_argument("--folding-benchmark",help="target profile folding benchmark to include")
    a = p.parse_args(argv)
    print(package(a.prepared,a.release,a.folding,a.folding_look,a.output,
                  production=a.production,production_shots=a.production_shot,shots=a.shot or SHOT_IDS,
                  include_folding=not a.skip_folding,
                  folding_benchmark=a.folding_benchmark,include_masters=a.include_masters))


if __name__=="__main__":
    main()
