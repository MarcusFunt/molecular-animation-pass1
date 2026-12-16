"""Encode and independently verify an audio-free review video."""

from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import uuid

from .rendering import frame_reusable
from .worker import sha256_file


def _run(args, timeout=180):
    try:
        result = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"media tool failed: {exc}") from exc
    if result.returncode:
        raise RuntimeError(f"media tool exited {result.returncode}: {result.stderr[-3000:]}")
    return result


def encode_review(frame_dir, output, *, frames, identity, width, height, fps, ffmpeg, ffprobe):
    frame_dir, output = Path(frame_dir).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError("review video already exists; choose a new output path")
    if (not frames or frames != list(range(frames[0], frames[0] + len(frames)))
            or frames[0] < 1 or type(fps) is not int or fps <= 0
            or width % 2 or height % 2):
        raise ValueError("video requires a contiguous frame range, positive fps and even dimensions")
    for frame in frames:
        if not frame_reusable(frame_dir / f"frame_{frame:04d}.png", frame_number=frame,
                              identity=identity, width=width, height=height):
            raise ValueError(f"missing, corrupt or stale frame {frame}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.stem + "." + uuid.uuid4().hex + ".partial.mp4")
    command = [str(ffmpeg), "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps),
               "-start_number", str(frames[0]), "-i", str(frame_dir / "frame_%04d.png"),
               "-frames:v", str(len(frames)), "-an", "-vf",
               "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,"
               "setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709",
               "-c:v", "libx264", "-pix_fmt", "yuv420p","-color_primaries","bt709",
               "-color_trc","iec61966-2-1","-colorspace","bt709","-color_range","tv",
               "-movflags", "+faststart", str(temporary)]
    try:
        _run(command)
        probe = _run([str(ffprobe), "-v", "error", "-count_frames", "-show_entries",
                      "stream=codec_type,codec_name,width,height,avg_frame_rate,nb_read_frames,duration,color_space,color_transfer,color_primaries,color_range:format=duration",
                      "-of", "json", str(temporary)])
        data = json.loads(probe.stdout)
        video = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
        audio = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
        if len(video) != 1 or audio:
            raise ValueError("review video must have one video stream and no audio")
        stream = video[0]
        # Blender's display PNG is sRGB encoded; preserve its transfer while
        # using BT.709 primaries and the BT.709 YUV matrix.
        tags = (stream.get("color_space"),stream.get("color_transfer"),
                stream.get("color_primaries"),stream.get("color_range"))
        if tags != ("bt709","iec61966-2-1","bt709","tv"):
            raise ValueError(f"review video has unexpected color tags: {tags}")
        count = int(stream.get("nb_read_frames", 0))
        actual_fps = Fraction(stream["avg_frame_rate"])
        duration = float(stream.get("duration") or data["format"]["duration"])
        if (count != len(frames) or actual_fps != fps or stream.get("width") != width
                or stream.get("height") != height or abs(duration - len(frames) / fps) > 1 / fps):
            raise ValueError("review video dimensions, count, rate or duration do not match")
        _run([str(ffmpeg), "-v", "error", "-xerror", "-i", str(temporary), "-f", "null", "-"])
        os.replace(temporary, output)
        return {"schema_version": 1, "sha256": sha256_file(output), "frame_identity": identity,
                "frame_count": count, "fps": str(actual_fps.numerator) + "/" + str(actual_fps.denominator),
                "duration_seconds": duration, "width": width, "height": height,
                "codec": stream.get("codec_name"), "audio_streams": len(audio),
                "color":{"space":stream.get("color_space"),"transfer":stream.get("color_transfer"),
                         "primaries":stream.get("color_primaries"),"range":stream.get("color_range")},
                "decoded_without_error": True, "encode_command": command[:-1] + [str(output)]}
    finally:
        if temporary.exists():
            temporary.unlink()
