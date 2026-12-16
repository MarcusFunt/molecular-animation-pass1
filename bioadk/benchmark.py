"""Measure consecutive target-profile frames before a full shot render."""

import argparse
import json
from pathlib import Path
import statistics
import threading
import time

from .production import SHOT_IDS, build_shot, inspect_built_scene
from .rendering import render_directory, render_identity, render_sequence
from .resources import gpu_status
from .worker import atomic_json


class GpuSampler:
    """Sample system-wide NVIDIA memory; other processes contribute."""

    def __init__(self):
        self.samples, self.stop = [],threading.Event()
        self.thread = threading.Thread(target=self._sample,daemon=True)

    def _sample(self):
        while not self.stop.is_set():
            rows = gpu_status()
            if rows:
                self.samples.append(rows)
            self.stop.wait(1)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self,*_):
        self.stop.set()
        self.thread.join(timeout=12)

    def peaks(self):
        peaks = {}
        for sample in self.samples:
            for row in sample:
                peaks[row["name"]] = max(peaks.get(row["name"],0),row["total_mib"]-row["free_mib"])
        return peaks


def benchmark(prepared, output, blender, profile, *, timeout=900, shots=SHOT_IDS):
    results = {}
    for shot in shots:
        folder,build = build_shot(Path(prepared)/shot,Path(output)/shot,blender)
        inspection = inspect_built_scene(folder,Path(prepared)/shot,blender)
        spec = json.loads((Path(prepared)/shot/"scene-spec.json").read_text(encoding="utf-8"))
        scene = folder/"scene.blend"
        identity = render_identity(scene,profile,blender)
        render_dir = render_directory(Path(output)/shot/"renders",identity)
        frames_dir = render_dir/"frames"
        mid = (spec["frame_end"]+1)//2
        frames = [1,mid,mid+1,mid+2]
        with GpuSampler() as gpu:
            started = time.monotonic()
            render = render_sequence(scene,frames_dir,frames,profile,blender,"native-review-1",timeout=timeout)
            elapsed = time.monotonic()-started
        if not render["render_report"]:
            report_path = next(frames_dir.glob("render-*.json"))
        else:
            report_path = Path(render["render_report"])
        report = json.loads(report_path.read_text(encoding="utf-8"))
        timings = [x["seconds"] for x in report["frames"]]
        warm = statistics.median(timings[1:] or timings)
        sizes = [p.stat().st_size for f in frames for p in (frames_dir/f"frame_{f:04d}.png",
                 frames_dir/f"frame_{f:04d}.exr") if p.is_file()]
        peak_gpu = gpu.peaks()
        result = {"schema_version":1,"shot_id":shot,"scene_sha256":build["scene_sha256"],
            "inspection":str(inspection),"profile":profile,"sample_frames":frames,"frame_seconds":timings,
            "warm_median_seconds":warm,"estimated_full_seconds":warm*spec["frame_end"],
            "estimated_master_and_png_bytes":sum(sizes)/len(frames)*spec["frame_end"] if sizes else None,
            "process_usage":report["process_usage"],"system_gpu_peak_used_mib":peak_gpu,
            "gpu_sampling":"system wide nvidia-smi, approximately one second; includes other processes",
            "elapsed_seconds":elapsed,"render_report":str(report_path)}
        atomic_json(render_dir/"benchmark.json",result)
        results[shot] = result
        print(shot,round(warm,2),"seconds/frame",flush=True)
    return results


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prepared",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--blender",required=True)
    p.add_argument("--device",choices=["CPU","OPTIX"],default="OPTIX")
    p.add_argument("--width",type=int,default=1920)
    p.add_argument("--height",type=int,default=1080)
    p.add_argument("--samples",type=int,default=128)
    p.add_argument("--shot",choices=["all",*SHOT_IDS],default="all")
    a = p.parse_args(argv)
    profile = {"engine":"CYCLES","width":a.width,"height":a.height,"fps":24,
               "samples":a.samples,"device":a.device,"master_exr":True}
    benchmark(a.prepared,a.output,a.blender,profile,shots=SHOT_IDS if a.shot == "all" else (a.shot,))


if __name__ == "__main__":
    main()
