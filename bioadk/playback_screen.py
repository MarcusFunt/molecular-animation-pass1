"""Screen decoded production videos for long static spans and abrupt changes."""

import argparse
import json
from pathlib import Path
import statistics
import subprocess

from .release_status import SHOTS
from .worker import atomic_json, sha256_file

WIDTH, HEIGHT = 160, 90
STATIC_THRESHOLD = 0.02
CUT_THRESHOLD = 20.0
MIN_STATIC_TRANSITIONS = 12


def analyze(data, width=WIDTH, height=HEIGHT):
    size = width * height
    if size <= 0 or len(data) % size or len(data) < 2 * size:
        raise ValueError("expected at least two complete grayscale frames")
    frames = [memoryview(data)[i:i+size] for i in range(0, len(data), size)]
    changes = [sum(abs(a-b) for a,b in zip(left,right))/size for left,right in zip(frames,frames[1:])]
    spans, start = [], None
    for i, change in enumerate([*changes, None]):
        if change is not None and change <= STATIC_THRESHOLD:
            if start is None:
                start = i
        elif start is not None:
            if i-start >= MIN_STATIC_TRANSITIONS:
                spans.append({"first_frame":start+1,"last_frame":i+1,"transitions":i-start})
            start = None
    ordered = sorted(changes)
    reference_changes = [sum(abs(a-b) for a,b in zip(frames[0],frame))/size for frame in frames]
    peak_index = max(range(len(frames)),key=reference_changes.__getitem__)
    # A local measure helps distinguish a small moving cue from a completely
    # static overview. Use the same peak frame as the global reference measure.
    tile_w,tile_h = min(16,width),min(15,height)
    tiles = []
    for y in range(0,height-tile_h+1,tile_h):
        for x in range(0,width-tile_w+1,tile_w):
            tiles.append(sum(abs(frames[0][row*width+col]-frames[peak_index][row*width+col])
                             for row in range(y,y+tile_h) for col in range(x,x+tile_w))/(tile_w*tile_h))
    return {"frame_count":len(frames),"mean_change_8bit":statistics.mean(changes),
            "median_change_8bit":statistics.median(changes),
            "p95_change_8bit":ordered[round(.95*(len(ordered)-1))],"max_change_8bit":max(changes),
            "max_change_from_first_8bit":reference_changes[peak_index],"peak_reference_frame":peak_index+1,
            "peak_reference_tile_change_8bit":max(tiles),
            "near_static_spans":spans,
            "abrupt_transitions":[{"from_frame":i+1,"to_frame":i+2,"change_8bit":v}
                                  for i,v in enumerate(changes) if v >= CUT_THRESHOLD]}


def screen(folder, ffmpeg):
    folder = Path(folder)
    video = folder/"production.mp4"
    media = json.loads((folder/"production-media.json").read_text(encoding="utf-8"))
    digest = sha256_file(video)
    if digest != media["sha256"]:
        raise ValueError(f"video hash mismatch: {video}")
    command = [str(ffmpeg),"-v","error","-i",str(video),"-map","0:v:0","-vf",
               f"scale={WIDTH}:{HEIGHT}:flags=area,format=gray","-fps_mode","passthrough",
               "-f","rawvideo","-pix_fmt","gray","pipe:1"]
    decoded = subprocess.run(command,check=True,capture_output=True,timeout=180).stdout
    result = analyze(decoded)
    if result["frame_count"] != media["frame_count"]:
        raise ValueError(f"decoded frame count mismatch: {video}")
    return {"video_sha256":digest,**result}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",default="deliverables/pass2")
    p.add_argument("--ffmpeg",required=True)
    p.add_argument("--shot",action="append",choices=SHOTS,help="screen selected shots; default is all")
    p.add_argument("--output",required=True)
    args = p.parse_args(argv)
    result = {"schema_version":1,"method":"Mean absolute grayscale pixel change between decoded frames at 160x90; reference measures compare with frame 1 in 16x15 tiles.",
              "thresholds":{"static_8bit":STATIC_THRESHOLD,"cut_8bit":CUT_THRESHOLD,
                            "minimum_static_transitions":MIN_STATIC_TRANSITIONS},
              "limit":"Flags suggest inspection; intentional dwells and small motions can trigger them.",
              "shots":{shot:screen(Path(args.root)/shot,args.ffmpeg) for shot in (args.shot or SHOTS)}}
    atomic_json(args.output,result)


if __name__ == "__main__":
    main()
