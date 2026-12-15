from pathlib import Path
import numpy as np,json
from scipy.spatial import cKDTree
import adk_covalent_screen as b
P=Path(__file__).resolve().parents[1]
d=np.load(P/'assets/adk_relaxed_heavy.npz')
z=d['coordinates'];res=d['residue'];names=d['atom'];x=b.x;y=b.y
assert z.shape==(24,len(x),3) and np.isfinite(z).all()
assert np.max(abs(z[0]-x))<1e-6 and np.max(abs(z[-1]-y))<1e-6
def lens(q,ij):return np.linalg.norm(q[ij[:,0]]-q[ij[:,1]],axis=1)
ref=lens(x,b.ij);vals=np.array([lens(q,b.ij) for q in z])
flags=(abs(vals-ref)/ref>.2)|(vals>2)
clashes=[]
for q in z:
 p=cKDTree(q).query_pairs(2,output_type='ndarray')
 clashes.append(int(np.sum(abs(res[p[:,0]]-res[p[:,1]])>1)) if len(p) else 0)
ca=np.flatnonzero(names=='CA')
link=[i for i in ca if any(abs(res[i]-k)<=1 for k in (30,59,122,159))]
step=np.linalg.norm(np.diff(z[:,ca],axis=0),axis=2)
out={'frames':24,'heavy_atoms':len(x),'ca_count':len(ca),'standard_bonds':len(b.ij),
 'flagged_bond_frames':int(flags.sum()),'clashes_under_2A_by_frame':clashes,
 'max_bond_relative_change':float((abs(vals-ref)/ref).max()),
 'max_adjacent_CA_A':float(step.max()),
 'max_adjacent_linker_CA_A':float(np.linalg.norm(np.diff(z[:,link],axis=0),axis=2).max()),
 'max_endpoint_linker_CA_A':float(np.linalg.norm(z[-1,link]-z[0,link],axis=1).max()),
 'classification':'constrained interpolation between experimental endpoints; no dynamics or validated pathway',
 'limitations':'Standard heavy atom covalent bonds only; excludes disulfides, ligands, hydrogen and nonstandard bonds.'}
(P/'reports/adk-relaxed-validation.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
assert not flags.any() and max(clashes)==0
