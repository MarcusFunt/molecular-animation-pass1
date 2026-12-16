"""Build and benchmark an illustrative dense mitochondrial context."""

import argparse
import json
from pathlib import Path
import subprocess

from .benchmark import GpuSampler
from .rendering import render_sequence
from .worker import atomic_json,sha256_file


def run_dense(scene, output, blender):
    scene,output,blender = Path(scene).resolve(),Path(output).resolve(),Path(blender).resolve()
    output.mkdir(parents=True,exist_ok=False)
    target,report = output/"dense.blend",output/"dense-scene.json"
    manifest = output/"manifest.json"
    atomic_json(manifest,{"scene":str(scene),"scene_sha256":sha256_file(scene),"output":str(target),"report":str(report)})
    script = Path(__file__).with_name("dense_worker.py").resolve()
    command = [str(blender),"--background","--factory-startup","--threads","8","--python-exit-code","1",
               "--python",str(script),"--",str(manifest)]
    result = subprocess.run(command,capture_output=True,text=True,errors="replace",timeout=600)
    (output/"build.log").write_text(result.stdout+"\n"+result.stderr,encoding="utf-8")
    if result.returncode or not target.is_file() or not report.is_file():
        raise RuntimeError("dense scene build failed; inspect build.log")
    profile = {"engine":"CYCLES","width":1920,"height":1080,"fps":24,"samples":128,
               "device":"OPTIX","master_exr":True}
    with GpuSampler() as gpu:
        render = render_sequence(target,output/"frames",[1,2,3],profile,blender,"native-review-1",timeout=900)
    atomic_json(output/"benchmark.json",{"schema_version":1,"profile":profile,
        "render":render,"system_gpu_peak_used_mib":gpu.peaks(),
        "note":"System wide GPU readings include other applications."})
    return output


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--blender",required=True)
    a = p.parse_args()
    print(run_dense(a.scene,a.output,a.blender))


if __name__ == "__main__":
    main()
