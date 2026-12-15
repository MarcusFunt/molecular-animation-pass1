"""Refine display-only midpoints; preserve all 24 original samples exactly."""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from threadpoolctl import threadpool_limits
threadpool_limits(limits=1)
p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
z=np.load(a.root/'assets/adk_relaxed_heavy.npz',allow_pickle=False)
src=z['coordinates'];res=z['residue'];names=z['atom'];n=len(res)
lookup={(int(r),str(s)):i for i,(r,s) in enumerate(zip(res,names))}
side={'ALA':'CA-CB','ARG':'CA-CB-CG-CD-NE-CZ-NH1 CZ-NH2',
'ASN':'CA-CB-CG-OD1 CG-ND2','ASP':'CA-CB-CG-OD1 CG-OD2','CYS':'CA-CB-SG',
'GLN':'CA-CB-CG-CD-OE1 CD-NE2','GLU':'CA-CB-CG-CD-OE1 CD-OE2','GLY':'',
'HIS':'CA-CB-CG-ND1-CE1-NE2-CD2-CG','ILE':'CA-CB-CG1-CD1 CB-CG2',
'LEU':'CA-CB-CG-CD1 CG-CD2','LYS':'CA-CB-CG-CD-CE-NZ',
'MET':'CA-CB-CG-SD-CE','PHE':'CA-CB-CG-CD1-CE1-CZ-CE2-CD2-CG',
'PRO':'CA-CB-CG-CD-N','SER':'CA-CB-OG','THR':'CA-CB-OG1 CB-CG2',
'TRP':'CA-CB-CG-CD1-NE1-CE2-CD2-CG CD2-CE3-CZ3-CH2-CZ2-CE2',
'TYR':'CA-CB-CG-CD1-CE1-CZ-CE2-CD2-CG CZ-OH','VAL':'CA-CB-CG1 CB-CG2'}
from Bio.PDB import MMCIFParser
chain=MMCIFParser(QUIET=True).get_structure('a',str(a.root/'assets/4AKE.cif'))[0]['A']
edges=set()
def add(x,y):
    if x in lookup and y in lookup:edges.add(tuple(sorted((lookup[x],lookup[y]))))
for r in chain:
    k=r.id[1]
    if r.id[0]!=' ' or r.resname not in side:continue
    for path in ('N-CA-C-O CA-C-OXT '+side[r.resname]).split():
        parts=path.split('-')
        for x,y in zip(parts,parts[1:]):add((k,x),(k,y))
    add((k,'C'),(k+1,'N'))
ij=np.array(sorted(edges))
assert len(ij)>1500
adj=[[] for _ in range(n)]
for i,j in ij:adj[i].append(j);adj[j].append(i)
ang=np.array(sorted({tuple(sorted((i,j))) for ns in adj for k,i in enumerate(ns) for j in ns[k+1:]}))
def lengths(q,pairs):return np.linalg.norm(q[pairs[:,0]]-q[pairs[:,1]],axis=1)
ref=lengths(src[0],ij)
def screen(q):
    l=lengths(q,ij);p=cKDTree(q).query_pairs(2,output_type='ndarray')
    return int(np.sum((abs(l-ref)/ref>.2)|(l>2))),int(np.sum(abs(res[p[:,0]]-res[p[:,1]])>1)) if len(p) else 0
def accumulate(g,p,v):
    for d in range(3):
        g[:,d]+=np.bincount(p[:,0],weights=v[:,d],minlength=n)
        g[:,d]-=np.bincount(p[:,1],weights=v[:,d],minlength=n)
def term(q,p,goal,weight,g,repel=False):
    v=q[p[:,0]]-q[p[:,1]];l=np.maximum(np.linalg.norm(v,axis=1),1e-10)
    d=l-goal
    if repel:d=np.minimum(d,0)
    accumulate(g,p,(2*weight*d/l)[:,None]*v)
    return weight*np.sum(d*d)
out=[];records=[]
for k in range(23):
    left,right=src[k],src[k+1];target=(left+right)/2
    before=screen(target);q=target.copy()
    optimizer=None
    if any(before):
        bl=(lengths(left,ij)+lengths(right,ij))/2
        al=(lengths(left,ang)+lengths(right,ang))/2
        p2=cKDTree(q).query_pairs(3.5,output_type='ndarray')
        p2=p2[abs(res[p2[:,0]]-res[p2[:,1]])>1]
        def fun(v):
            q=v.reshape(n,3);g=.2*(q-target);f=.1*np.sum((q-target)**2)
            f+=term(q,ij,bl,3000,g);f+=term(q,ang,al,100,g)
            if len(p2):f+=term(q,p2,2.1,150,g,True)
            return float(f),g.ravel()
        opt=minimize(fun,q.ravel(),jac=True,method='L-BFGS-B',
                     options={'maxiter':600,'ftol':1e-11,'maxcor':12})
        q=opt.x.reshape(n,3)
        optimizer={'success':bool(opt.success),'message':str(opt.message),
                   'objective':float(opt.fun),'iterations':int(opt.nit)}
    after=screen(q)
    records.append({'between_samples':[k,k+1],'before':before,'after':after,'optimizer':optimizer})
    out.extend([left,q])
    print(k,before,after,flush=True)
out.append(src[-1]);out=np.array(out)
assert all(screen(q)==(0,0) for q in out), 'Refined path still fails geometry screen'
np.savez_compressed(a.out/'adk_display_refined.npz',coordinates=out)
(a.out/'refinement.json').write_text(json.dumps({'method':'Only midpoints failing standard heavy-bond or nonlocal distance screen were optimized with bond, angle-distance and repulsion restraints. Source frames unchanged.',
    'standard_bonds':len(ij),'frames':len(out),'records':records,
    'limitations':'Display interpolation. No validated pathway, solvent, forces or kinetics. Nonstandard bonds and hydrogens excluded.'},indent=2))
