"""Inspect deposited Chignolin trajectories without changing source files."""
from pathlib import Path
import zipfile, shutil, json, hashlib, sys, time
import numpy as np
from MDAnalysis.lib.distances import minimize_vectors
import MDAnalysis as mda
from Bio.PDB import PDBParser
from Bio.SeqUtils import seq1
P=Path(r'D:\projects\molecular-animation\pass1')
archive=P/'assets'/'Chignolin.zip'
out=P/'assets'/'chignolin'
out.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as z:
    for name in ['Chignolin/5awl.pdb']+[f'Chignolin/{kind}/nvt_prod_{i}.{kind}' for i in range(1,6) for kind in ('tpr','xtc')]:
        target=out/Path(name).name
        if not target.exists() or target.stat().st_size != z.getinfo(name).file_size:
            with z.open(name) as src, target.open('wb') as dst: shutil.copyfileobj(src,dst,1024*1024)
ref=PDBParser(QUIET=True).get_structure('ref',out/'5awl.pdb')
chains=[c for c in ref.get_chains() if len([r for r in c if 'CA' in r])>=5]
print('reference chains',[(c.id,[(r.resname,r.id[1]) for r in c if 'CA' in r]) for c in chains],flush=True)
rc=[r for r in chains[0] if 'CA' in r]
R=np.array([r['CA'].coord for r in rc],dtype=float)
seq=''.join(seq1(r.resname) for r in rc)
def rmsd(x,y):
    a=x-x.mean(0); b=y-y.mean(0)
    u,s,vt=np.linalg.svd(a.T@b)
    D=np.eye(3);D[-1,-1]=np.linalg.det(u@vt)
    return float(np.sqrt(np.mean(np.sum((a@(u@D@vt)-b)**2,axis=1))))
pairs=[(i,j) for i in range(len(R)) for j in range(i+3,len(R)) if np.linalg.norm(R[i]-R[j])<8.0]
if not pairs: raise RuntimeError('No native reference contacts')
results=[]
for i in range(1,6):
    u=mda.Universe(str(out/f'nvt_prod_{i}.tpr'),str(out/f'nvt_prod_{i}.xtc'))
    ca=u.select_atoms('protein and name CA')
    s=''.join(seq1(x.resname) for x in ca.residues)
    print('trajectory',i,'sequence',s,'frames',len(u.trajectory),flush=True)
    if s!=seq: raise RuntimeError(f'Sequence mismatch {s} vs {seq}')
    samples=[]
    for f in np.unique(np.linspace(0,len(u.trajectory)-1,200,dtype=int)):
        ts=u.trajectory[int(f)]
        x=ca.positions.astype(float)
        # Reconstruct a continuous CA trace across periodic boundaries.
        box=np.asarray(ts.dimensions[:3],dtype=float)
        if np.all(box>0):
            dx=minimize_vectors(np.diff(x,axis=0),ts.dimensions)
            x=np.vstack((x[0],x[0]+np.cumsum(dx,axis=0)))
        q=sum(np.linalg.norm(x[a]-x[b])<8.0 for a,b in pairs)/len(pairs)
        samples.append({'frame':int(f),'time_ps':float(ts.time),'rmsd_A':rmsd(x,R),'native_contact_fraction':float(q)})
    results.append({'trajectory':i,'frames':len(u.trajectory),'samples':samples})
    print('range',i,min(x['rmsd_A'] for x in samples),max(x['rmsd_A'] for x in samples),flush=True)
report={'source':'Zenodo 10.5281/zenodo.6349893 Chignolin.zip v0.2','archive_md5':'8db494d229df84635853811c2fb1d0be','reference':'5AWL chain '+chains[0].id,'sequence':seq,'native_contacts':len(pairs),'definition':'CA RMSD after Kabsch; reference CA contacts <8 A with sequence separation >=3; 200 evenly spaced frames per trajectory','trajectories':results}
(P/'reports'/'chignolin-probe.json').write_text(json.dumps(report,indent=2))