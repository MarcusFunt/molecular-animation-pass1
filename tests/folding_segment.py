"""Extract a chronological, aligned CA trace from deposited MD, without inventing frames."""
from pathlib import Path
import json, hashlib
import numpy as np
import MDAnalysis as mda
from MDAnalysis.lib.distances import minimize_vectors
from Bio.PDB import PDBParser
from Bio.SeqUtils import seq1
P=Path(r'D:\projects\molecular-animation\pass1')
A=P/'assets'/'chignolin'
u=mda.Universe(str(A/'nvt_prod_2.tpr'),str(A/'nvt_prod_2.xtc'))
ca=u.select_atoms('protein and name CA')
ref=PDBParser(QUIET=True).get_structure('ref',A/'5awl.pdb')
res=[r for r in next(ref.get_chains()) if 'CA' in r]
R=np.array([r['CA'].coord for r in res],dtype=float)
assert ''.join(seq1(r.resname) for r in ca.residues)==''.join(seq1(r.resname) for r in res)
pairs=[(i,j) for i in range(len(R)) for j in range(i+3,len(R)) if np.linalg.norm(R[i]-R[j])<8]
frames=np.rint(np.linspace(0,150,24)).astype(int)
result=[]
for frame in frames:
    ts=u.trajectory[int(frame)]
    x=ca.positions.astype(float)
    box=np.asarray(ts.dimensions[:3],dtype=float)
    dx=minimize_vectors(np.diff(x,axis=0),ts.dimensions)
    x=np.vstack((x[0],x[0]+np.cumsum(dx,axis=0)))
    a=x-x.mean(0);b=R-R.mean(0)
    U,S,V=np.linalg.svd(a.T@b);D=np.eye(3);D[-1,-1]=np.linalg.det(U@V)
    assert np.all((np.linalg.norm(dx,axis=1)>3.4)&(np.linalg.norm(dx,axis=1)<4.2)),(frame,dx)
    aligned=a@(U@D@V)+R.mean(0)
    result.append({'frame':int(frame),'time_ps':float(ts.time),
       'rmsd_A':float(np.sqrt(np.mean(np.sum((aligned-R)**2,axis=1)))),
       'native_contact_fraction':sum(np.linalg.norm(x[i]-x[j])<8 for i,j in pairs)/len(pairs),
       'ca_A':aligned.tolist()})
assert result[0]['rmsd_A']>4 and result[-1]['rmsd_A']<2 and result[-1]['native_contact_fraction']>=.75, (result[0],result[-1])
report={'source':'Zenodo 10.5281/zenodo.6349893 v0.2, nvt_prod_2.xtc + nvt_prod_2.tpr',
 'reference':'5AWL chain A','method':'CA triclinic minimum-image reconstruction and Kabsch alignment to 5AWL; frames sampled chronologically 0–150, no interpolation',
 'native_contact_definition':'CA pairs <8 A in reference, sequence separation >=3',
 'source_frame_indices':frames.tolist(),'samples':result}
(P/'reports'/'chignolin-segment.json').write_text(json.dumps(report,indent=2))
print('Folding endpoints',result[0]['rmsd_A'],result[-1]['rmsd_A'],result[-1]['native_contact_fraction'])