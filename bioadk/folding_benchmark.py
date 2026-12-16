"""Measure the target profile on a folding still and consecutive frames."""

import argparse
import json
from pathlib import Path
import statistics
import time

from .benchmark import GpuSampler
from .rendering import render_sequence
from .worker import atomic_json, sha256_file


def measure(scene, output, blender, profile):
    output = Path(output).resolve()
    frames = [1,120,121,122]
    with GpuSampler() as gpu:
        started = time.monotonic()
        render = render_sequence(scene,output/"frames",frames,profile,blender,"native-review-1",timeout=900)
        elapsed = time.monotonic()-started
    path = Path(render["render_report"]) if render["render_report"] else next((output/"frames").glob("render-*.json"))
    report = json.loads(path.read_text(encoding="utf-8"))
    seconds = [row["seconds"] for row in report["frames"]]
    warm = statistics.median(seconds[1:] or seconds)
    sizes = [p.stat().st_size for f in frames for p in (output/"frames"/f"frame_{f:04d}.png",
             output/"frames"/f"frame_{f:04d}.exr") if p.is_file()]
    result = {"schema_version":1,"shot_id":"folding","scene_sha256":sha256_file(scene),"profile":profile,
        "sample_frames":frames,"frame_seconds":seconds,"warm_median_seconds":warm,
        "estimated_full_seconds":warm*240,"estimated_master_and_png_bytes":sum(sizes)/len(frames)*240,
        "process_usage":report["process_usage"],"system_gpu_peak_used_mib":gpu.peaks(),
        "gpu_sampling":"system wide nvidia-smi; includes other processes","elapsed_seconds":elapsed}
    atomic_json(output/"benchmark.json",result)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("scene","output","blender"):
        p.add_argument("--"+name,required=True)
    a = p.parse_args(argv)
    profile = json.loads((Path(__file__).resolve().parents[1]/"manifests/pass2-render-profiles.json")
                         .read_text(encoding="utf-8"))["profiles"]["target"]
    print(measure(a.scene,a.output,a.blender,profile))


if __name__=="__main__":
    main()
