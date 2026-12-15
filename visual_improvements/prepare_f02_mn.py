"""Export the modeled F02 display coordinates as a Molecular Nodes trajectory."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import MDAnalysis as mda

p=argparse.ArgumentParser()
p.add_argument("--root",type=Path,required=True)
p.add_argument("--run",type=Path,required=True)
a=p.parse_args()
out=a.run/"f02-molecularnodes"
out.mkdir(exist_ok=False)
src=a.root/"assets/adk_relaxed_heavy.npz"
dense=a.run/"data/adk_display_refined.npz"
base=np.load(src,allow_pickle=False)
q=np.load(dense,allow_pickle=False)["coordinates"][:,base["atom"]=="CA"]
res=base["residue"][base["atom"]=="CA"]
lines=(a.root/"assets/adk_relaxed_ca.pdb").read_text(encoding="utf-8").splitlines()
atoms=[s for s in lines[:next(i for i,s in enumerate(lines) if s.startswith("ENDMDL"))]
       if s.startswith("ATOM")]
assert len(atoms)==len(res)==214
assert [int(s[22:26]) for s in atoms]==res.tolist()
top=out/"adk-ca.pdb"
top.write_text("\n".join(atoms+["END",""]),encoding="ascii")
u=mda.Universe(str(top))
initial=u.atoms.positions.copy()
assert np.max(abs(initial-q[0]))<0.0006
with mda.Writer(str(out/"adk-display.dcd"),n_atoms=214) as writer:
    for frame in q:
        u.atoms.positions=frame.astype(np.float32)
        writer.write(u.atoms)
np.save(out/"expected-ca.npy",q)
check=mda.Universe(str(top),str(out/"adk-display.dcd"))
read=np.array([check.atoms.positions.copy() for _ in check.trajectory])
err=float(np.max(abs(read-q)))
assert read.shape==q.shape and err<2e-5,err
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
(out/"mapping.json").write_text(json.dumps({"frames":47,"sites":214,
    "source_sha256":sha(dense),"topology_sha256":sha(top),"dcd_sha256":sha(out/"adk-display.dcd"),
    "max_roundtrip_error_A":err,"residues":res.tolist(),
    "classification":"Modeled constrained path between experimental endpoints. DCD frames carry display order only."},indent=2))
print("F02 Molecular Nodes input prepared",err)
