"""Summarize pinned Pass 1 versions without machine-specific executable paths."""
import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath
import yaml

p=argparse.ArgumentParser()
p.add_argument("--root",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
m=a.root/"manifests"
source=yaml.safe_load((m/"install-manifest.yaml").read_text(encoding="utf-8-sig"))
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
env={}
for name,value in source["environments"].items():
    lock=m/(name+".lock.txt")
    env[name]={"python":value["python"].split()[0],"packages":value["packages"],
               "lock":lock.name if lock.is_file() else None,
               "lock_sha256":sha(lock) if lock.is_file() else None}
profiles={}
for ext in source["blender_extensions"]:
    parts=ext["path"].replace("\\","/").split("/")
    if "profiles" in parts:
        profile=parts[parts.index("profiles")+1]
    else:
        profile=ext["profile"]
    profiles.setdefault(profile,[]).append({k:ext.get(k) for k in
                                             ("id","version","license","blender_min")})
locks={f.name:sha(f) for f in sorted(m.glob("*.lock.txt"))}
report={"schema":1,"scope":"Recorded Pass 1 Windows x64 environment",
        "repositories":source["repositories"],"python_environments":env,
        "blender":{"version":"5.2.4 LTS","embedded_python":"3.13.13","profiles":profiles},
        "lock_sha256":locks,
        "node":{"version":"24.15.0","package_manager":"pnpm@10.33.4",
                "lock":"mol-view-stories/pnpm-lock.yaml"},
        "tools":{"uv":"0.11.21","git":"2.44.0.windows.1","ffmpeg":"8.1",
                 "chimerax":"1.13"},
        "extension_archives":{"proteinblender-1.3.1-windows_x64.zip":
            "See proteinblender-1.3.1-windows_x64.zip.sha256.txt",
            "blender_gala-0.3.0.zip":"See blender_gala-0.3.0.zip.sha256.txt",
            "molecularnodes":"Local snapshot verified in the closure run. See reproduction evidence."},
        "limits":["Python locks pin versions but do not pin wheel hashes.",
                  "The Molecular Nodes snapshot is a local copy of the tested installed extension.",
                  "ChimeraX is subject to UCSF noncommercial terms."]}
a.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("Portable manifest",len(env),"environments",len(locks),"locks")
