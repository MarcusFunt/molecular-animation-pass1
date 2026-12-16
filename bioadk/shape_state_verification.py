"""Compare saved shape state inspection for original and corrected scenes."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from .package_release import find_build
from .worker import atomic_json, sha256_file


def inspect(scene, spec, blender):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        report = root/"inspection.json"
        manifest = root/"manifest.json"
        atomic_json(manifest,{"scene_path":str(scene.resolve()),"scene_sha256":sha256_file(scene),
            "spec_path":str(spec.resolve()),"spec_sha256":sha256_file(spec),"output_path":str(report.resolve())})
        script = Path(__file__).with_name("inspect_scene.py").resolve()
        proc = subprocess.run([str(blender),"--background","--factory-startup","--threads","4",
            "--python-exit-code","1","--python",str(script),"--",str(manifest)],
            capture_output=True,text=True,errors="replace",timeout=120)
        if not report.is_file():
            raise RuntimeError("Blender inspection did not produce a report: " + proc.stderr[-1000:])
        result = json.loads(report.read_text(encoding="utf-8"))
        if not result["shape_state_checks"]:
            raise ValueError("scene has no mapped shape states")
        return {"scene_sha256":result["scene_sha256"],"passed":result["passed"],
                "shape_state_checks":result["shape_state_checks"],"issues":result["issues"],
                "exit_code":proc.returncode}


def verify(prepared, original, corrected, blender):
    prepared, original, corrected = map(Path,(prepared,original,corrected))
    shots = {}
    for shot in ("transcription","translation"):
        spec = prepared/shot/"scene-spec.json"
        digest = sha256_file(spec)
        rows = {}
        for name,root in (("original",original),("corrected",corrected)):
            folder,_ = find_build(root/shot,digest)
            rows[name] = inspect(folder/"scene.blend",spec,blender)
        rows["passed"] = (not rows["original"]["passed"] and rows["original"]["exit_code"] != 0
                          and rows["corrected"]["passed"] and rows["corrected"]["exit_code"] == 0)
        shots[shot] = rows
    return {"schema_version":1,"passed":all(x["passed"] for x in shots.values()),"shots":shots}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("prepared","original","corrected","blender","output"):
        parser.add_argument("--"+name,required=True)
    args = parser.parse_args(argv)
    result = verify(args.prepared,args.original,args.corrected,args.blender)
    atomic_json(args.output,result)
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
