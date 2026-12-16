"""Compare two same-size display PNGs using RGB error and PSNR."""

import argparse
import math
from pathlib import Path
import struct
import subprocess

from .worker import atomic_json, sha256_file


def compare_images(reference, candidate, ffmpeg):
    def load(path):
        path = Path(path)
        with path.open("rb") as stream:
            header = stream.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
            raise ValueError("input must be a PNG")
        dimensions = struct.unpack(">II",header[16:24])
        result = subprocess.run([str(ffmpeg),"-v","error","-i",str(path),"-frames:v","1",
            "-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True,timeout=180)
        if result.returncode or len(result.stdout)!=dimensions[0]*dimensions[1]*3:
            raise ValueError("PNG decode failed")
        return dimensions,result.stdout
    a,x = load(reference)
    b,y = load(candidate)
    if a!=b:
        raise ValueError("image dimensions differ")
    total = sum(abs(i-j) for i,j in zip(x,y))
    squared = sum((i-j)**2 for i,j in zip(x,y))
    return {"schema_version":1,"width":a[0],"height":a[1],
        "reference_sha256":sha256_file(reference),"candidate_sha256":sha256_file(candidate),
        "mean_absolute_error_8bit":total/len(x),
        "psnr_db":20*math.log10(255/math.sqrt(squared/len(x))) if squared else None}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("reference","candidate","ffmpeg","output"):
        p.add_argument("--"+name,required=True)
    a = p.parse_args(argv)
    atomic_json(a.output,compare_images(a.reference,a.candidate,a.ffmpeg))


if __name__=="__main__":
    main()
