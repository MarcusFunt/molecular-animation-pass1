"""Run an owned Blender render worker with periodic resource checks."""

import json
import os
from pathlib import Path
import subprocess
import time

from .worker import atomic_json, validate_request, verify_result


def run_render_worker(request, blender_executable, budget, *, timeout=600, interval=15):
    validate_request(request)
    if request["operation"] != "render" or timeout <= 0 or interval <= 0:
        raise ValueError("invalid guarded render request")
    output = Path(request["output_dir"])
    owner = json.loads((output/".bioadk-render.lock").read_text(encoding="utf-8"))
    if owner.get("job_id") != request["job_id"]:
        raise ValueError("render operation requires exclusive output ownership")
    executable = Path(blender_executable).resolve()
    if not executable.is_file():
        raise ValueError("Blender executable does not exist")
    req = output/f"request-{request['job_id']}.json"
    result_path = output/f"result-{request['job_id']}.json"
    log_path = output/f"worker-{request['job_id']}.log"
    if any(p.exists() for p in (req,result_path,log_path)):
        raise ValueError("job ID already exists in output directory")
    threads = os.environ.get("BIOADK_THREADS","8")
    if not threads.isdigit() or not 1 <= int(threads) <= 64:
        raise ValueError("BIOADK_THREADS must be an integer from 1 to 64")
    atomic_json(req,request)
    script = Path(__file__).with_name("blender_worker.py").resolve()
    cmd = [str(executable),"--background","--factory-startup","--threads",threads,"--python-exit-code","1",
           "--python",str(script),"--",str(req)]
    budget.check()
    started = time.monotonic()
    proc = subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,errors="replace")
    try:
        while True:
            remaining = timeout-(time.monotonic()-started)
            if remaining <= 0:
                raise RuntimeError(f"render worker timed out after {timeout} seconds")
            try:
                stdout,stderr = proc.communicate(timeout=min(interval,remaining))
                break
            except subprocess.TimeoutExpired:
                budget.check()
    except BaseException as exc:
        # Only terminate the process this function started. Completed frames remain reusable.
        if proc.poll() is None:
            proc.kill()
        stdout,stderr = proc.communicate()
        log_path.write_text(stdout+"\n--- stderr ---\n"+stderr+"\nStopped: "+str(exc)+"\n",encoding="utf-8")
        raise RuntimeError(f"render worker stopped; see {log_path}: {exc}") from exc
    log_path.write_text(stdout+"\n--- stderr ---\n"+stderr,encoding="utf-8")
    try:
        result = json.loads(result_path.read_text(encoding="utf-8"))
        return verify_result(request,result,proc.returncode)
    except (OSError,ValueError) as exc:
        raise RuntimeError(f"invalid render worker result; see {log_path}: {exc}") from exc
