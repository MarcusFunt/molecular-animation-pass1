"""Local Blender worker protocol and independent result validation."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import uuid


_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
_OPERATIONS = {"probe", "build", "build_shot", "inspect", "render"}


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + "." + uuid.uuid4().hex + ".partial")
    try:
        temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def _safe_name(value):
    return (isinstance(value, str) and value not in {"", ".", ".."}
            and Path(value).name == value and "/" not in value and "\\" not in value)


def validate_request(request):
    expected = {"schema_version", "job_id", "operation", "input_manifest", "output_dir",
                "required_artifacts", "profile_id"}
    if not isinstance(request, dict) or set(request) != expected:
        raise ValueError("worker request has missing or unknown fields")
    if type(request["schema_version"]) is not int or request["schema_version"] != 1:
        raise ValueError("unsupported worker request schema version")
    if not isinstance(request["job_id"], str) or not _ID.fullmatch(request["job_id"]):
        raise ValueError("invalid worker job ID")
    if request["operation"] not in _OPERATIONS:
        raise ValueError("worker operation is not allowlisted")
    if not isinstance(request["profile_id"], str) or not _ID.fullmatch(request["profile_id"]):
        raise ValueError("invalid compatibility profile ID")
    if not isinstance(request["output_dir"], str) or not Path(request["output_dir"]).is_absolute():
        raise ValueError("output directory must be an absolute path")
    required = request["required_artifacts"]
    if not isinstance(required, list) or not required or not all(_safe_name(x) for x in required):
        raise ValueError("required artifacts must be nonempty safe file names")
    if len(set(required)) != len(required):
        raise ValueError("duplicate required artifact")
    manifest = request["input_manifest"]
    if request["operation"] == "probe":
        if manifest is not None:
            raise ValueError("probe must not have an input manifest")
    elif not isinstance(manifest, str) or not Path(manifest).is_absolute() or not Path(manifest).is_file():
        raise ValueError("input manifest must name an existing absolute file")
    return request


def verify_result(request, result, returncode):
    if returncode != 0:
        raise ValueError(f"Blender worker exited with status {returncode}")
    if not isinstance(result, dict) or type(result.get("schema_version")) is not int or result.get("schema_version") != 1:
        raise ValueError("missing or unsupported worker result")
    for field in ("job_id", "operation", "profile_id"):
        if result.get(field) != request[field]:
            raise ValueError(f"worker result {field} does not match request")
    if result.get("status") != "succeeded":
        raise ValueError("worker did not report success")
    runtime = result.get("runtime")
    if (not isinstance(runtime, dict) or any(not isinstance(runtime.get(key), str) or not runtime[key]
            for key in ("executable", "blender_version", "build_hash", "python_version", "platform"))
            or not isinstance(runtime.get("enabled_extensions"), list)
            or any(not isinstance(item, str) for item in runtime["enabled_extensions"])):
        raise ValueError("worker result is missing runtime identity")
    if not isinstance(result.get("warnings"), list) or any(not isinstance(item, str) for item in result["warnings"]):
        raise ValueError("worker result warnings must be a list of strings")
    artifacts = result.get("artifacts")
    if not isinstance(artifacts, list):
        raise ValueError("worker result does not list artifacts")
    seen = set()
    root = Path(request["output_dir"]).resolve()
    for item in artifacts:
        if not isinstance(item, dict) or not _safe_name(item.get("path")):
            raise ValueError("invalid worker artifact path")
        name = item["path"]
        if name in seen:
            raise ValueError("worker listed a duplicate artifact")
        seen.add(name)
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file() or sha256_file(path) != item.get("sha256"):
            raise ValueError(f"worker artifact missing, outside output, or hash mismatch: {name}")
    if not set(request["required_artifacts"]).issubset(seen):
        raise ValueError("worker result is missing required artifacts")
    return result


def run_worker(request, blender_executable, *, timeout=300):
    """Launch one local Blender job, persist its logs and validate its result."""
    validate_request(request)
    executable = Path(blender_executable).resolve()
    if not executable.is_file():
        raise ValueError("Blender executable does not exist")
    output = Path(request["output_dir"])
    output.mkdir(parents=True, exist_ok=True)
    if request["operation"] == "render":
        try:
            owner = json.loads((output / ".bioadk-render.lock").read_text(encoding="utf-8"))
            if owner.get("job_id") != request["job_id"]:
                raise ValueError("render lock belongs to a different job")
        except (OSError, ValueError, AttributeError) as exc:
            raise ValueError("render operation requires exclusive output ownership") from exc
    req = output / f"request-{request['job_id']}.json"
    result_path = output / f"result-{request['job_id']}.json"
    log_path = output / f"worker-{request['job_id']}.log"
    if any(p.exists() for p in (req, result_path, log_path)):
        raise ValueError("job ID already exists in output directory")
    atomic_json(req, request)
    script = Path(__file__).with_name("blender_worker.py").resolve()
    threads = os.environ.get("BIOADK_THREADS","8")
    if not threads.isdigit() or not 1 <= int(threads) <= 64:
        raise ValueError("BIOADK_THREADS must be an integer from 1 to 64")
    cmd = [str(executable), "--background", "--factory-startup", "--threads", threads, "--python-exit-code", "1",
           "--python", str(script), "--", str(req)]
    try:
        completed = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        log_path.write_text(f"Worker timed out after {timeout} seconds.\n", encoding="utf-8")
        raise RuntimeError(f"Blender worker timed out; see {log_path}") from exc
    log_path.write_text(completed.stdout + "\n--- stderr ---\n" + completed.stderr, encoding="utf-8")
    try:
        result = json.loads(result_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Blender did not produce a readable result; see {log_path}") from exc
    try:
        return verify_result(request, result, completed.returncode)
    except ValueError as exc:
        raise RuntimeError(f"{exc}; see {log_path}") from exc
