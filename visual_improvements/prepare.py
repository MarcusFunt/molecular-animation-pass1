"""Prepare traceable display data from the existing Pass 1 fixtures."""
from pathlib import Path
import argparse, json
import numpy as np
from Bio.PDB import PDBParser
from scipy.spatial import cKDTree

p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
P=a.root
d=np.load(P/'assets/adk_relaxed_heavy.npz',allow_pickle=False)
z=d['coordinates'];res=d['residue'];names=d['atom']
assert z.shape==(24,len(res),3) and np.isfinite(z).all()
ca=np.flatnonzero(names=='CA')
assert len(ca)==214
linear=np.array([(1-t)*z[0]+t*z[-1] for t in np.linspace(0,1,47)])
refined=np.load(a.out/'adk_display_refined.npz',allow_pickle=False)['coordinates']
assert refined.shape==(47,len(res),3) and np.allclose(refined[::2],z)
lookup={(int(r),str(n)):i for i,(r,n) in enumerate(zip(res,names))}
bonds=[]
for r in sorted(set(res.tolist())):
    for x,y in [((r,'N'),(r,'CA')),((r,'CA'),(r,'C')),((r,'C'),(r,'O')),((r,'C'),(r+1,'N'))]:
        if x in lookup and y in lookup: bonds.append((lookup[x],lookup[y]))
bonds=np.array(bonds)
def lengths(q): return np.linalg.norm(q[:,bonds[:,0]]-q[:,bonds[:,1]],axis=2)
base=lengths(z[:1])[0]
linlen=lengths(linear);rel=abs(linlen-base)/base
k=int(np.unravel_index(rel[1:-1].argmax(),rel[1:-1].shape)[1])
i,j=bonds[k]
bondlabel=f"{res[i]}:{names[i]} – {res[j]}:{names[j]}"
def domain(r):
    if any(abs(int(r)-v)<=1 for v in (30,59,122,159)):return 3
    if 30<=r<=59:return 1
    if 122<=r<=159:return 2
    return 0
def interp(x):
    return np.array([x[min(int(t),22)]*(1-(t-min(int(t),22)))+x[min(int(t),22)+1]*(t-min(int(t),22))
                     for t in np.linspace(0,23,47)])
metrics={}
for label,dense in [('linear',linear),('constrained',refined)]:
    lens=lengths(dense)
    err=abs(lens-base)/base
    clashes=[]
    for frame in dense:
        pairs=cKDTree(frame).query_pairs(2,output_type='ndarray')
        clashes.append(int(np.sum(abs(res[pairs[:,0]]-res[pairs[:,1]])>1)) if len(pairs) else 0)
    metrics[label]={'max_backbone_relative_change':float(err.max()),
        'flagged_backbone_bond_frames':int(np.sum((err>.2)|(lens>2))),
        'max_nonlocal_heavy_pairs_under_2A':max(clashes),
        'selected_bond_A':lens[:,k].tolist()}
out={'residue':res[ca].tolist(),'groups':[domain(r) for r in res[ca]],
     'constrained':refined[:,ca].tolist(),'linear':linear[:,ca].tolist(),
     'bond':bondlabel,'bond_reference_A':float(base[k]),'metrics':metrics,
     'classification':'4AKE to 1AKE, chain A; modeled interpolation, not a measured pathway',
     'display_refinement':'24 original modeled samples plus 23 display midpoints; failing midpoints refined with restraints. See refinement.json.',
     'screen':'Backbone N-CA, CA-C, C-O and peptide C-N. Nonlocal heavy pairs exclude residue separations <=1. Hydrogens, ligands, disulfides and other nonstandard bonds excluded.'}
models=list(PDBParser(QUIET=True).get_structure('f03',str(P/'assets/f03_proteinmotion.pdb')))
ca_models=[[at for at in m.get_atoms() if at.name=='CA'] for m in models]
assert len(ca_models)==24 and all(len(m)==214 for m in ca_models)
ids=[at.get_parent().id[1] for at in ca_models[0]]
assert all([at.get_parent().id[1] for at in m]==ids for m in ca_models)
xyz=np.array([[at.coord for at in m] for m in ca_models],dtype=float)
core=np.array([domain(r)==0 for r in ids])
ref=xyz[0,core];aligned=[]
for q in xyz:
    a0=q[core].mean(0);b0=ref.mean(0)
    u,s,v=np.linalg.svd((q[core]-a0).T@(ref-b0))
    D=np.eye(3);D[-1,-1]=np.linalg.det(u@v)
    aligned.append(((q-a0)@(u@D@v)+b0).tolist())
out['f03']={'xyz':aligned,'residue':ids,'groups':[domain(r) for r in ids],
    'source_frames':json.loads((P/'reports/f03-mapping.json').read_text())['source_frames'],
    'classification':'DIMS transition-path samples; core aligned for display, no equilibrium timescale'}
fold=json.loads((P/'reports/chignolin-segment.json').read_text())
refpath=P/'assets/chignolin/5awl.pdb'
if not refpath.exists():refpath=P/'assets/5AWL.pdb'
refmodel=next(iter(PDBParser(QUIET=True).get_structure('ref',str(refpath))))
refca=[at for at in refmodel.get_atoms() if at.name=='CA']
refxyz=np.array([at.coord for at in refca],dtype=float)
assert len(refxyz)==len(fold['samples'][0]['ca_A'])
pairs=[(i,j) for i in range(len(refxyz)) for j in range(i+3,len(refxyz))
       if np.linalg.norm(refxyz[i]-refxyz[j])<8]
foldxyz=np.array([s['ca_A'] for s in fold['samples']])
contact_states=[[bool(np.linalg.norm(q[i]-q[j])<8) for i,j in pairs] for q in foldxyz]
assert np.allclose([sum(v)/len(pairs) for v in contact_states],
                   [s['native_contact_fraction'] for s in fold['samples']])
out['fold']={'xyz':[s['ca_A'] for s in fold['samples']],
    'time_ps':[s['time_ps'] for s in fold['samples']],
    'rmsd_A':[s['rmsd_A'] for s in fold['samples']],
    'native_fraction':[s['native_contact_fraction'] for s in fold['samples']],
    'source_frames':fold['source_frame_indices'],'contact_pairs':pairs,'contact_states':contact_states,
    'classification':'Chronological Chignolin MD segment; C-alpha trace aligned to 5AWL'}
extra=a.out/'supplement.json'
if extra.exists():out.update(json.loads(extra.read_text(encoding='utf-8')))
rig=a.out/'rig-path.json'
if rig.exists():out['rig']=json.loads(rig.read_text(encoding='utf-8'))
(a.out/'display.json').write_text(json.dumps(out,separators=(',',':'),allow_nan=False),encoding='utf-8')
(a.out/'geometry-screen.json').write_text(json.dumps({'bond':bondlabel,'reference_A':float(base[k]),'metrics':metrics,'rules':out['screen']},indent=2),encoding='utf-8')
print('Prepared',len(ca),'AdK sites;',len(ids),'F03 sites;',bondlabel)
