"""Verify a fresh environment, reproduced shot specs and a completed pilot."""

import argparse
import json
from pathlib import Path
import re
import subprocess

from .worker import atomic_json, sha256_file


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def normalize(name):
    return re.sub(r"[-_.]+","-",name).lower()


def verify(python, lock, pilot, reference, reproduction):
    code = ("import importlib.metadata as m,json,platform; "
            "print(json.dumps({'python':platform.python_version(),'platform':platform.system(),"
            "'packages':{d.metadata['Name']:d.version for d in m.distributions()}}))")
    env = json.loads(subprocess.run([str(python),"-c",code],check=True,capture_output=True,
                                    text=True,timeout=60).stdout)
    packages = {normalize(k):v for k,v in env["packages"].items()}
    pinned = {normalize(m.group(1)):m.group(2) for line in Path(lock).read_text(encoding="utf-8").splitlines()
              if (m:=re.fullmatch(r"([\w.-]+)==([^\s;]+)",line.strip()))}
    a,b = read(Path(pilot)/"run.json"),read(Path(reference)/"run.json")
    repro = read(reproduction)
    checks = {"locked_packages_match":all(packages.get(k)==v for k,v in pinned.items()),
              "fresh_scene_specs_match":repro["passed"],"pilot_technical_passed":a["technical_status"]=="passed",
              "pilot_sources_match":a["source_hashes"]==b["source_hashes"],
              "pilot_preparation_matches":a["prepared_sha256"]==b["prepared_sha256"],
              "pilot_video_hash_matches":sha256_file(Path(pilot)/"review.mp4")==a["video_sha256"],
              "pilot_scene_hash_matches":sha256_file(Path(pilot)/"jobs/scene.blend")==a["scene_sha256"]}
    return {"schema_version":1,"passed":all(checks.values()),"checks":checks,"python":env["python"],
            "platform":env["platform"],"lock_sha256":sha256_file(lock),"packages":packages,
            "reproduction_sha256":sha256_file(reproduction),"pilot_frames":a["frame_count"],
            "pilot_prepared_sha256":a["prepared_sha256"],"pilot_scene_sha256":a["scene_sha256"],
            "pilot_video_sha256":a["video_sha256"],"scope":"Fresh virtual environment on the same workstation."}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("python","lock","pilot","reference","reproduction","output"):
        p.add_argument("--"+name,required=True)
    a = p.parse_args(argv)
    result = verify(a.python,a.lock,a.pilot,a.reference,a.reproduction)
    atomic_json(a.output,result)
    if not result["passed"]:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
