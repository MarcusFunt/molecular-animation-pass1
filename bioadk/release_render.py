"""Render the Pass 2 shots with versioned profiles and resumable stages."""

import argparse
import json
from pathlib import Path

from .production import SHOT_IDS,run_shot
from .rendering import validate_profile


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("prepared","output","blender","ffmpeg","ffprobe"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--profiles",default=str(Path(__file__).resolve().parents[1]/"manifests/pass2-render-profiles.json"))
    p.add_argument("--profile",choices=["inspection","visual","candidate","target"],required=True)
    p.add_argument("--shot",choices=["all",*SHOT_IDS],default="all")
    p.add_argument("--timeout",type=int,default=3600)
    p.add_argument("--max-output-gib",type=float,default=20)
    p.add_argument("--min-free-gib",type=float,default=2)
    p.add_argument("--min-free-vram-mib",type=int,default=512)
    p.add_argument("--min-free-ram-mib",type=int,default=512)
    p.add_argument("--min-runtime-vram-mib",type=int,default=128)
    a = p.parse_args(argv)
    profiles = json.loads(Path(a.profiles).read_text(encoding="utf-8"))
    if profiles["schema_version"] != 1:
        raise ValueError("unsupported render profile schema")
    profile = validate_profile(profiles["profiles"][a.profile])
    for shot in (SHOT_IDS if a.shot == "all" else (a.shot,)):
        print("Processing",shot,a.profile,flush=True)
        result = run_shot(Path(a.prepared)/shot,Path(a.output)/shot,blender=a.blender,
            ffmpeg=a.ffmpeg,ffprobe=a.ffprobe,profile=profile,timeout=a.timeout,
            max_output_gib=a.max_output_gib,min_free_gib=a.min_free_gib,
            min_free_vram_mib=a.min_free_vram_mib,min_free_ram_mib=a.min_free_ram_mib,
            min_runtime_vram_mib=a.min_runtime_vram_mib)
        print("Completed",shot,result["render_dir"],flush=True)


if __name__ == "__main__":
    main()
