"""Reproduce one locked Python environment in a new, isolated directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--lock", required=True, type=Path)
    p.add_argument("--python", required=True, type=Path)
    p.add_argument("--expected-python", required=True)
    p.add_argument("--destination", required=True, type=Path)
    p.add_argument("--uv", default=shutil.which("uv"))
    p.add_argument("--offline", action="store_true")
    a = p.parse_args()
    if not a.uv or not a.lock.is_file() or not a.python.is_file():
        p.error("A uv executable, lock file and Python interpreter are required")
    if a.destination.exists():
        p.error("Destination must not exist")
    version = subprocess.check_output([str(a.python), "-c",
        "import platform;print(platform.python_version())"], text=True).strip()
    if version != a.expected_python:
        p.error(f"Interpreter {version} does not match {a.expected_python}")
    a.destination.mkdir(parents=True)
    log = a.destination/"reproduction.log"
    result = {"python":str(a.python),"python_version":version,"lock":str(a.lock),
              "lock_sha256":hashlib.sha256(a.lock.read_bytes()).hexdigest(),"steps":[]}
    env = a.destination/"venv"
    python = env/("Scripts/python.exe" if os.name == "nt" else "bin/python")
    commands = [
        [a.uv,"venv","--python",str(a.python),str(env)],
        [a.uv,"pip","sync",str(a.lock),"--python",str(python),"--index-url","https://pypi.org/simple"],
        [a.uv,"pip","check","--python",str(python)],
        [str(python),"-c","import sys; print(sys.version)"],
    ]
    try:
        with log.open("wb") as stream:
            for cmd in commands:
                if a.offline and cmd[0] == a.uv:
                    cmd.insert(1, "--offline")
                start = time.monotonic()
                stream.write((json.dumps(cmd)+"\\n").encode()); stream.flush()
                proc = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT)
                result["steps"].append({"command":cmd,"exit_code":proc.returncode,
                                        "seconds":round(time.monotonic()-start,2)})
                if proc.returncode:
                    raise RuntimeError(f"Command exited {proc.returncode}")
        result["status"] = "passed"
    except Exception as exc:
        result.update(status="failed",error=str(exc))
    (a.destination/"reproduction.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(result["status"], a.destination)
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
