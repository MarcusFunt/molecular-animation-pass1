"""Recreate and smoke-test one isolated Molecular Nodes Blender profile."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--blender",type=Path,required=True)
    p.add_argument("--destination",type=Path,required=True)
    p.add_argument("--pdb",type=Path,required=True)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument("--snapshot-installed",type=Path)
    source.add_argument("--archive",type=Path)
    p.add_argument("--sha256")
    a=p.parse_args()
    if a.destination.exists() or not a.blender.is_file() or not a.pdb.is_file():
        p.error("Use an existing Blender and PDB and a new destination")
    if a.archive and (not a.sha256 or sha(a.archive)!=a.sha256.lower()):
        p.error("Archive requires a matching SHA-256")
    if a.snapshot_installed and not (a.snapshot_installed/"blender_manifest.toml").is_file():
        p.error("Snapshot source must be an installed extension directory")
    a.destination.mkdir(parents=True)
    archive=a.archive or a.destination/"molecularnodes-local-snapshot.zip"
    if a.snapshot_installed:
        with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for f in sorted(a.snapshot_installed.rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts and f.suffix!=".pyc":
                    info=zipfile.ZipInfo(f.relative_to(a.snapshot_installed).as_posix(),(2020,1,1,0,0,0))
                    info.compress_type=zipfile.ZIP_DEFLATED
                    z.writestr(info,f.read_bytes())
    base=a.destination/"profile"
    base.mkdir()
    env=os.environ.copy()
    for key,sub in [("BLENDER_USER_RESOURCES",""),("BLENDER_USER_CONFIG","config"),
        ("BLENDER_USER_SCRIPTS","scripts"),("BLENDER_USER_EXTENSIONS","extensions"),
        ("BLENDER_USER_DATAFILES","datafiles")]:
        target=base/sub if sub else base
        target.mkdir(parents=True,exist_ok=True)
        env[key]=str(target.resolve())
    repo=base/"extensions/pass1local"
    script=Path(__file__).with_name("verify_mn_profile.py")
    commands=[
        [a.blender,"--command","extension","repo-add","pass1local","--name","Pass1Local","--directory",repo],
        [a.blender,"--command","extension","install-file","--repo","pass1local",archive],
        [a.blender,"-b","--python-exit-code","1","--python",script,
         "--",a.pdb.resolve(),(a.destination/"smoke").resolve()],
    ]
    result={"archive":str(archive),"sha256":sha(archive),
            "source":"local installed extension snapshot" if a.snapshot_installed else "verified archive",
            "steps":[]}
    try:
        with (a.destination/"reproduction.log").open("wb") as log:
            for cmd in commands:
                cmd=list(map(str,cmd))
                proc=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
                result["steps"].append({"command":cmd,"exit_code":proc.returncode})
                if proc.returncode:
                    raise RuntimeError(f"Exit {proc.returncode}")
        assert (a.destination/"smoke/ubiquitin.png").stat().st_size>0
        assert (a.destination/"smoke/profile-verification.json").is_file()
        result["status"]="passed"
    except Exception as exc:
        result.update(status="failed",error=str(exc))
    (a.destination/"reproduction.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(result["status"],a.destination)
    return 0 if result["status"]=="passed" else 1


if __name__=="__main__":
    raise SystemExit(main())
