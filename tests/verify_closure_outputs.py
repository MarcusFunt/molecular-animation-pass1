"""Verify the additional controller and Molecular Nodes closure outputs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"visual_improvements"))
from validation_checks import check_frames, check_video_stream


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--run",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    probe,ffmpeg=shutil.which("ffprobe"),shutil.which("ffmpeg")
    if not probe or not ffmpeg: p.error("ffprobe and ffmpeg are required")
    root=a.run
    clips=[
        ("rig",root/"runs/rig",(960,540),root/"deliverables/proteinblender_controllers.mp4",(1280,720)),
        ("f02",root/"f02-molecularnodes/frames",(640,360),
         root/"f02-molecularnodes/f02-molecularnodes.mp4",(640,360))]
    result={}
    for name,folder,native,video,encoded in clips:
        frames=check_frames(folder,47,native)
        data=json.loads(subprocess.check_output([probe,"-v","error","-show_streams","-of","json",str(video)]))
        assert len(data["streams"])==1
        stream=data["streams"][0]
        check_video_stream(stream,47,encoded,24)
        assert stream["codec_type"]=="video" and abs(float(stream["duration"])-47/24)<.02
        subprocess.run([ffmpeg,"-v","error","-xerror","-i",str(video),"-f","null","-"],check=True)
        result[name]={"status":"passed","frames":len(frames),"native_resolution":native,
            "encoded_resolution":encoded,"fps":24,"decoded":True,"video_sha256":sha(video),
            "viewport_min_fraction":min(f["foreground_fraction"] for f in frames),
            "viewport_edge_frames":[i+1 for i,f in enumerate(frames) if f["touches_edge"]]}
    a.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print("Verified controller and Molecular Nodes clips")
if __name__=="__main__":
    main()
