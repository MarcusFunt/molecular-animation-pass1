"""Verified frame checkpoints and resumable render jobs."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import struct
import uuid
import zlib

from .contracts import canonical_hash
from .worker import atomic_json, sha256_file
from .guarded_worker import run_render_worker
from .resources import GpuSampler, RenderBudget, preflight


def validate_profile(profile):
    base = {"engine","width","height","fps"}
    if not isinstance(profile,dict):
        raise ValueError("render profile must be an object")
    engine = profile.get("engine")
    if engine not in {"BLENDER_WORKBENCH","BLENDER_EEVEE_NEXT","CYCLES"}:
        raise ValueError("unsupported render engine")
    expected = base if engine == "BLENDER_WORKBENCH" else base|{"samples","device","master_exr"}
    if (set(profile) != expected or any(type(profile[k]) is not int or profile[k] <= 0 for k in ("width","height","fps"))
            or profile["width"] > 4096 or profile["height"] > 4096):
        raise ValueError("invalid render profile")
    if engine != "BLENDER_WORKBENCH":
        if (type(profile["samples"]) is not int or not 1 <= profile["samples"] <= 256
                or type(profile["master_exr"]) is not bool
                or profile["device"] not in ({"CPU","OPTIX"} if engine == "CYCLES" else {"AUTO"})):
            raise ValueError("invalid production render settings")
    return profile


def validate_exr(path):
    with Path(path).open("rb") as stream:
        if stream.read(4) != b"\x76\x2f\x31\x01" or Path(path).stat().st_size < 128:
            raise ValueError("invalid OpenEXR master")


def validate_png(path, *, width, height):
    """Check PNG framing, chunk CRCs, dimensions and complete pixel stream."""
    data = Path(path).read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("invalid PNG signature")
    position, header, compressed, ended = 8, None, bytearray(), False
    while position < len(data):
        if position + 12 > len(data):
            raise ValueError("truncated PNG chunk")
        size = struct.unpack_from(">I", data, position)[0]
        end = position + 12 + size
        if end > len(data):
            raise ValueError("truncated PNG data")
        kind = data[position + 4:position + 8]
        body = data[position + 8:position + 8 + size]
        crc = struct.unpack_from(">I", data, position + 8 + size)[0]
        if zlib.crc32(kind + body) & 0xffffffff != crc:
            raise ValueError("PNG chunk CRC mismatch")
        if header is None and kind != b"IHDR":
            raise ValueError("PNG header must be first")
        if kind == b"IHDR":
            if header is not None or len(body) != 13:
                raise ValueError("invalid PNG header")
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            compressed.extend(body)
        elif kind == b"IEND":
            if body or end != len(data):
                raise ValueError("invalid PNG end")
            ended = True
            break
        position = end
    if not ended or not header or not compressed:
        raise ValueError("incomplete PNG")
    actual_width, actual_height, depth, color, compression, filtering, interlace = header
    if (actual_width, actual_height) != (width, height) or not (1 <= width <= 4096 and 1 <= height <= 4096):
        raise ValueError("PNG dimensions do not match the render profile")
    if depth != 8 or color not in (2, 6) or compression or filtering or interlace:
        raise ValueError("PNG must be non-interlaced 8-bit RGB or RGBA")
    stride = 1 + width * (3 if color == 2 else 4)
    expected = stride * height
    try:
        decoder = zlib.decompressobj()
        raw = decoder.decompress(bytes(compressed), expected + 1)
    except zlib.error as exc:
        raise ValueError("invalid compressed PNG pixels") from exc
    if len(raw) != expected or decoder.unconsumed_tail or decoder.unused_data or not decoder.eof:
        raise ValueError("incomplete or oversized PNG pixel stream")
    if any(raw[row * stride] > 4 for row in range(height)):
        raise ValueError("invalid PNG scanline filter")
    return actual_width, actual_height


def write_checkpoint(frame_path, *, frame_number, identity, width, height, master_exr=False):
    if type(frame_number) is not int or frame_number < 1:
        raise ValueError("frame number must be positive")
    if not isinstance(identity, str) or not re.fullmatch(r"[0-9a-f]{64}", identity):
        raise ValueError("frame identity must be a SHA-256")
    validate_png(frame_path, width=width, height=height)
    record = {"schema_version": 1, "frame": frame_number, "identity": identity,
              "width": width, "height": height, "sha256": sha256_file(frame_path)}
    if master_exr:
        master = Path(frame_path).with_suffix(".exr")
        validate_exr(master)
        record["master_sha256"] = sha256_file(master)
    atomic_json(Path(frame_path).with_suffix(".json"), record)
    return record


def frame_reusable(frame_path, *, frame_number, identity, width, height, master_exr=False):
    try:
        path = Path(frame_path)
        record = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        if any(record.get(k) != v for k, v in {"schema_version": 1, "frame": frame_number,
               "identity": identity, "width": width, "height": height}.items()):
            return False
        validate_png(path, width=width, height=height)
        if master_exr:
            master = path.with_suffix(".exr")
            validate_exr(master)
            if record.get("master_sha256") != sha256_file(master):
                return False
        return record.get("sha256") == sha256_file(path)
    except (OSError, ValueError, TypeError, AttributeError, struct.error):
        return False


def render_identity(scene_path, profile, blender_executable):
    return canonical_hash({"scene_sha256": sha256_file(scene_path), "profile": profile,
                           "blender_sha256": sha256_file(blender_executable),
                           "worker_sha256": sha256_file(Path(__file__).with_name("blender_worker.py"))})


def render_directory(root, identity):
    """Use short cache paths on Windows while checking the full identity."""
    if not isinstance(identity,str) or not re.fullmatch(r"[0-9a-f]{64}",identity):
        raise ValueError("invalid render identity")
    root = Path(root)
    legacy = root/identity
    if legacy.is_dir() and ((legacy/"run.json").is_file() or (legacy/"benchmark.json").is_file()
                            or len(str(legacy.resolve())) <= 150):
        return legacy
    folder = root/("render-"+identity[:24])
    folder.mkdir(parents=True,exist_ok=True)
    marker = folder/"identity.json"
    try:
        with marker.open("x",encoding="utf-8") as stream:
            json.dump({"schema_version":1,"identity":identity},stream)
    except FileExistsError:
        if json.loads(marker.read_text(encoding="utf-8")).get("identity") != identity:
            raise ValueError("render cache identity collision")
    return folder


@contextmanager
def exclusive_render_lock(output_dir, job_id):
    """Keep one writer in a frame directory from validation through publication."""
    path = Path(output_dir) / ".bioadk-render.lock"
    owner = {"job_id": job_id, "pid": os.getpid()}
    try:
        with path.open("x", encoding="utf-8") as stream:
            json.dump(owner, stream)
    except FileExistsError as exc:
        raise RuntimeError(f"render directory is locked: {path}") from exc
    try:
        yield
    finally:
        try:
            if json.loads(path.read_text(encoding="utf-8")) == owner:
                path.unlink()
        except (OSError, ValueError):
            pass


def render_sequence(scene_path, output_dir, frames, profile, blender_executable, profile_id,
                    *, timeout=600, max_output_gib=20, min_free_gib=2, min_free_vram_mib=512,
                    min_free_ram_mib=512, min_runtime_vram_mib=128):
    """Render only missing or invalid PNGs for this exact scene and profile."""
    scene_path, output_dir = Path(scene_path).resolve(), Path(output_dir).resolve()
    executable = Path(blender_executable).resolve()
    if not scene_path.is_file() or not executable.is_file():
        raise ValueError("scene and Blender executable must exist")
    validate_profile(profile)
    if (not isinstance(frames, list) or not frames or any(type(f) is not int or f < 1 for f in frames)
            or frames != sorted(set(frames))):
        raise ValueError("frames must be sorted, unique positive integers")
    output_dir.mkdir(parents=True, exist_ok=True)
    resources = preflight(output_dir,profile,len(frames),max_output_gib=max_output_gib,min_free_gib=min_free_gib,
                          min_free_vram_mib=min_free_vram_mib)
    budget = RenderBudget(output_dir,profile,max_output_gib=max_output_gib,min_free_gib=min_free_gib,
                          min_free_ram_mib=min_free_ram_mib,min_runtime_vram_mib=min_runtime_vram_mib)
    job_id = "render-" + uuid.uuid4().hex
    with exclusive_render_lock(output_dir, job_id), GpuSampler() as gpu:
        result = _render_sequence_locked(scene_path, output_dir, frames, profile, executable, profile_id, job_id, timeout, budget)
        return {**result,"resource_preflight":resources,"system_gpu_peak_used_mib":gpu.peaks(),
                "gpu_measurement":"system wide nvidia-smi; includes other processes","runtime_budget":budget.report()}


def _render_sequence_locked(scene_path, output_dir, frames, profile, executable, profile_id, job_id, timeout, budget):
    scene_hash = sha256_file(scene_path)
    identity = render_identity(scene_path, profile, executable)
    kwargs = {"identity": identity, "width": profile["width"], "height": profile["height"],
              "master_exr":profile.get("master_exr",False)}
    reused = [f for f in frames if frame_reusable(output_dir / f"frame_{f:04d}.png", frame_number=f, **kwargs)]
    pending = [f for f in frames if f not in reused]
    report_path = None
    if pending:
        manifest_path = output_dir / f"manifest-{job_id}.json"
        atomic_json(manifest_path, {"schema_version": 1, "scene_path": str(scene_path),
                                   "scene_sha256": scene_hash, "identity": identity,
                                   "frames": pending, "profile": profile})
        report_name = f"{job_id}.json"
        request = {"schema_version": 1, "job_id": job_id, "operation": "render",
                   "input_manifest": str(manifest_path), "output_dir": str(output_dir),
                   "required_artifacts": [report_name], "profile_id": profile_id}
        run_render_worker(request, executable, budget, timeout=timeout)
        report_path = str(output_dir / report_name)
    invalid = [f for f in frames if not frame_reusable(output_dir / f"frame_{f:04d}.png", frame_number=f, **kwargs)]
    if invalid:
        raise RuntimeError(f"render produced invalid or stale frames: {invalid}")
    return {"identity": identity, "reused_frames": reused, "rendered_frames": pending,
            "render_report": report_path}
