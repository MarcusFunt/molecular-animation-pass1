"""Verify the corrected scenes, native image sequences and encoded review copies."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from validation_checks import check_frames, check_video_stream


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", type=Path, required=True)
    a = p.parse_args()
    probe, ffmpeg = shutil.which("ffprobe"), shutil.which("ffmpeg")
    if not probe or not ffmpeg:
        raise SystemExit("ffprobe and ffmpeg are required")
    report = {"run":str(a.run), "clips":{}}
    for kind, video in [("openmm","openmm_amplified"),("assembly","assembly_orbit")]:
        folder = a.run/"runs"/kind
        frames = check_frames(folder, 47, (960,540))
        path = a.run/"deliverables"/(video+".mp4")
        cmd = [probe,"-v","error","-show_streams","-show_format","-of","json",str(path)]
        streams = json.loads(subprocess.check_output(cmd))
        assert len(streams["streams"]) == 1, "Expected a single video stream"
        stream = streams["streams"][0]
        assert stream["codec_type"] == "video"
        check_video_stream(stream, 47, (1280,720), 24)
        assert abs(float(stream["duration"])-47/24) < .02
        subprocess.run([ffmpeg,"-v","error","-xerror","-i",str(path),"-f","null","-"],check=True)
        artifacts = [folder/(kind+".blend"),path,a.run/"data/display.json",
                     a.run/"deliverables"/(video+"_sheet.png")]
        report["clips"][kind] = {
            "status":"passed", "stream":stream, "decoded":True,
            "viewport_min_fraction":min(f["foreground_fraction"] for f in frames),
            "viewport_edge_frames":[i+1 for i,f in enumerate(frames) if f["touches_edge"]],
            "viewport_frames":frames, "sha256":{str(x):sha(x) for x in artifacts}}
    (a.run/"media-validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Validated both corrected clips and all 94 native frames")


if __name__ == "__main__":
    main()
