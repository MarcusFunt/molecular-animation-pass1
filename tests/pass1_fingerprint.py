"""Content-addressed evidence for independent Pass 1 tests."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

SCHEMA = 2
ENV_KEYS = ("BLENDER_USER_RESOURCES", "BLENDER_USER_CONFIG", "BLENDER_USER_SCRIPTS",
            "BLENDER_USER_EXTENSIONS", "BLENDER_USER_DATAFILES", "PYTHONUTF8",
            "CUDA_VISIBLE_DEVICES", "OMP_NUM_THREADS", "PASS1_BLENDER",
            "PASS1_ENV_ROOT", "PASS1_PROFILE_ROOT")
_hash_cache = {}
_versions = {}


def digest_file(path):
    p = Path(path)
    stat = p.stat()
    key = (str(p.resolve()), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    if key not in _hash_cache:
        h = hashlib.sha256()
        with p.open("rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        _hash_cache[key] = h.hexdigest()
    return _hash_cache[key]


def inventory(paths, base=None):
    result = {}
    for path in sorted(map(Path, paths), key=str):
        key = str(path.relative_to(base)) if base else str(path)
        if path.is_file():
            result[key] = digest_file(path)
        elif path.is_dir():
            result[key] = inventory((p for p in path.rglob("*") if p.is_file()), path)
        else:
            result[key] = None
    return result


def source_inventory(root, profile=None):
    root = Path(root)
    files = []
    for folder, patterns in (("tests", ("*.py", "*.cjs", "*.js", "*.ts")), ("visual_improvements", ("*.py",)),
                             ("manifests", ("*.lock.txt", "*.commit.txt", "*.yaml", "*.csv", "*.json", "*.sha256.txt")),
                             ("assets", ("*.pdb", "*.cif", "*.psf", "*.dcd", "*.xtc", "*.tpr", "*.npz", "*.npy", "*.json", "*.csv", "*.zip", "*.mvsj", "*.simularium"))):
        for pattern in patterns:
            files.extend(p for p in (root/folder).rglob(pattern)
                         if "__pycache__" not in p.parts)
    data = {"project": inventory(set(files), root)}
    if profile:
        p = Path(profile)
        selected = [q for q in p.rglob("*") if q.is_file()
                    and "__pycache__" not in q.parts
                    and q.suffix.lower() in (".py", ".toml", ".json", ".zip", ".whl", ".pyd", ".dll", ".so", ".blend")]
        data["profile"] = inventory(selected, p) if p.is_dir() else {"missing": str(p)}
    return data


def executable_identity(command):
    exe = shutil.which(str(command)) or str(command)
    p = Path(exe)
    if not p.is_file():
        return {"path": exe, "missing": True}
    key = str(p.resolve())
    if key not in _versions:
        try:
            flag = "-version" if p.stem.lower() in ("ffmpeg", "ffprobe") else "--version"
            proc = subprocess.run([key, flag], capture_output=True, timeout=20)
            version = (proc.stdout + proc.stderr).decode("utf-8", errors="replace")[:2000]
            code = proc.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            version, code = str(exc), None
        _versions[key] = {"path": key, "sha256": digest_file(p), "version": version, "version_exit": code}
    return _versions[key]


def fingerprint(command, cwd, env, inputs, outputs):
    record = {"schema": SCHEMA, "command": list(map(str, command)),
              "cwd": str(Path(cwd).resolve()), "executable": executable_identity(command[0]),
              "environment": {k: env.get(k) for k in ENV_KEYS},
              "inputs": inputs, "expected_outputs": list(map(str, outputs))}
    raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return {"sha256": hashlib.sha256(raw).hexdigest(), "record": record}


def reusable(prior, current):
    if not prior or prior.get("status") != "passed":
        return False, "no eligible previous pass"
    if prior.get("fingerprint", {}).get("sha256") != current["sha256"]:
        return False, "input fingerprint changed or missing"
    try:
        log = Path(prior["log"])
        if not log.is_file() or digest_file(log) != prior["log_sha256"]:
            return False, "log missing or changed"
        actual = inventory(map(Path, prior["expected_outputs"]))
        if actual != prior["output_hashes"] or any(v is None for v in actual.values()):
            return False, "output missing or changed"
    except (KeyError, OSError):
        return False, "incomplete evidence record"
    return True, "matching fingerprint and output hashes"
