"""Compare a decoded review frame with its display PNG reference."""

import argparse
import math
import subprocess

from .worker import atomic_json,sha256_file


def _rgb(command):
    p = subprocess.run(command,capture_output=True,timeout=180)
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf-8",errors="replace")[-2000:])
    return p.stdout


def compare(frame, video, ffmpeg, *, index=0, width, height):
    common = [str(ffmpeg),"-hide_banner","-loglevel","error"]
    reference = _rgb(common+["-i",str(frame),"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"])
    decoded = _rgb(common+["-i",str(video),"-vf",
        f"select=eq(n\\,{index}),scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24",
        "-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"])
    size = width*height*3
    if len(reference) != size or len(decoded) != size:
        raise ValueError("decoded color comparison dimensions differ")
    histogram = [0]*256
    total, squares = 0,0
    for a,b in zip(reference,decoded):
        diff = abs(a-b)
        histogram[diff] += 1
        total += diff
        squares += diff*diff
    cumulative, p95 = 0,0
    for p,count in enumerate(histogram):
        cumulative += count
        if cumulative >= size*.95:
            p95 = p
            break
    rmse = math.sqrt(squares/size)
    return {"schema_version":1,"frame_sha256":sha256_file(frame),"video_sha256":sha256_file(video),
        "video_frame_index":index,"mean_absolute_error_8bit":total/size,"p95_absolute_error_8bit":p95,
        "psnr_db":20*math.log10(255/rmse) if rmse else None,
        "method":"RGB display PNG compared with BT.709 matrix decoded limited range video",
        "screen_passed":total/size <= 8 and p95 <= 25,
        "limit":"Compression and chroma subsampling cause differences; visual review remains separate."}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("frame","video","ffmpeg","output"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--index",type=int,default=0)
    p.add_argument("--width",type=int,required=True)
    p.add_argument("--height",type=int,required=True)
    a = p.parse_args(argv)
    result = compare(a.frame,a.video,a.ffmpeg,index=a.index,width=a.width,height=a.height)
    atomic_json(a.output,result)
    if not result["screen_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
