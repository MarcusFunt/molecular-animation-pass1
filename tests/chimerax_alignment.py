"""Run inside ChimeraX with --nogui --exit. Independent F02 superposition."""
from pathlib import Path
import json
import numpy as np
from chimerax.core.commands import run
from chimerax.atomic import AtomicStructure
P=Path(r'D:\projects\molecular-animation\pass1')
def q(p): return '"' + p.as_posix() + '"'
run(session,"open "+q(P/"assets"/"4AKE.cif"))
run(session,"open "+q(P/"assets"/"1AKE.cif"))
models=sorted(session.models.list(type=AtomicStructure),key=lambda m:m.id)
assert len(models)==2
run(session,"matchmaker #1 to #2")
a,b=models
def ca(m):
    return {r.number:r.atoms[r.atoms.names=="CA"][0].scene_coord
            for r in m.residues if r.chain_id=="A" and "CA" in r.atoms.names}
A,B=ca(a),ca(b);keys=sorted(A.keys()&B.keys())
assert len(keys)>100
dist=np.array([np.linalg.norm(A[k]-B[k]) for k in keys])
rms=float(np.sqrt(np.mean(dist**2)))
assert np.isfinite(rms)
run(session,"color #1 #459ec9")
run(session,"color #2 #e59843")
run(session,"cartoon")
run(session,"view")
run(session,"save "+q(P/"tests"/"chimerax-aligned.cxs"))

out={"structures":["4AKE chain A","1AKE chain A"],"matched_ca":len(keys),
     "rmsd_all_matched_ca_A":rms,"method":"ChimeraX Matchmaker default; RMSD recomputed over matched numbered CA atoms after superposition",
     "ca_pairs":[{"residue":int(k),"open":list(map(float,A[k])),"closed":list(map(float,B[k]))} for k in keys]}
(P/"reports"/"chimerax-alignment.json").write_text(json.dumps(out,indent=2))
print("PASS",out)