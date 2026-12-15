"""Prepare display-only diagnostics for saved ProDy, OpenMM and assembly tests."""
import argparse,json
from pathlib import Path
import numpy as np
from Bio.PDB import PDBParser
import MDAnalysis as mda
from coordinate_sampling import resample_coordinates, displacement_metrics
p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args();P=a.root
def align(q,ref):
    x=q-q.mean(0);y=ref-ref.mean(0)
    u,s,v=np.linalg.svd(x.T@y);d=np.eye(3);d[-1,-1]=np.linalg.det(u@v)
    return x@(u@d@v)+ref.mean(0)
model=next(iter(PDBParser(QUIET=True).get_structure('ubq',str(P/'assets/1UBQ.pdb'))))
ca=[x for x in model.get_atoms() if x.name=='CA']
xyz=np.array([x.coord for x in ca],dtype=float)
mode=np.load(P/'reports/prody_mode1.npy',allow_pickle=False).reshape(-1,3)
assert mode.shape==xyz.shape and len(ca)==76
mode=mode/max(np.linalg.norm(mode,axis=1))*3
prody=[(xyz+np.sin(t)*mode).tolist() for t in np.linspace(0,2*np.pi,47)]
u=mda.Universe(str(P/'assets/1ubq_openmm_topology.pdb'),str(P/'assets/1ubq_openmm_short.dcd'))
atoms=u.select_atoms('protein and name CA')
assert len(u.trajectory)==10 and atoms.n_atoms==76
raw_list=[];times=[]
for ts in u.trajectory:
 raw_list.append(atoms.positions.copy());times.append(float(ts.time))
raw=np.array(raw_list,dtype=float)
aligned=np.array([align(q,raw[0]) for q in raw])
rmsd=np.sqrt(np.mean(np.sum((aligned-aligned[0])**2,axis=2),axis=1))
scaled=aligned[0]+5*(aligned-aligned[0])
assembly=json.loads((P/'assets/F05-ca.json').read_text())
assert len(assembly)==4999
out={'prody':{'xyz':prody,'groups':[0]*76,'classification':'ANM mode 1, sinusoidal display, maximum displacement 3 Å'},
 'openmm':{'xyz':resample_coordinates(scaled).tolist(),'groups':[0]*76,'rmsd_A':rmsd.tolist(),'time_ps':times,'units':'angstrom','atom_ids':[f'{a.segid}:{a.resid}:{a.resname}:{a.name}' for a in atoms],
 'classification':'OpenMM 0.2 ps ubiquitin, aligned to first frame. Displacements amplified 5x for display.'},
 'assembly':assembly}
(a.out/'openmm-display-metrics.json').write_text(json.dumps(displacement_metrics(resample_coordinates(scaled)), indent=2), encoding='utf-8')
(a.out/'supplement.json').write_text(json.dumps(out,separators=(',',':'),allow_nan=False),encoding='utf-8')
print('Prepared ProDy',len(ca),'CA, OpenMM',len(raw),'frames, assembly',len(assembly))
