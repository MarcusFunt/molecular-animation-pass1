"""Illustrative constrained F02 interpolation. No MD or physical pathway is implied."""
from pathlib import Path
import json
import numpy as np
from threadpoolctl import threadpool_limits
threadpool_limits(limits=1)
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation,Slerp
import adk_covalent_screen as base
P=Path(__file__).resolve().parents[1]
x,y,keys,ij=base.x,base.y,base.keys,base.ij
n=len(x);res=np.array([k[0] for k in keys])
adj=[[] for _ in range(n)]
for a,b in ij:adj[a].append(b);adj[b].append(a)
angles=set()
for neighbours in adj:
 for i,a in enumerate(neighbours):
  for b in neighbours[i+1:]: angles.add(tuple(sorted((a,b))))
ang=np.array(sorted(angles))
def lengths(z,p):return np.linalg.norm(z[p[:,0]]-z[p[:,1]],axis=1)
bx,by=lengths(x,ij),lengths(y,ij)
ax,ay=lengths(x,ang),lengths(y,ang)
domains=[]
for lo,hi in [(30,59),(122,159)]:
 idx=np.flatnonzero((res>=lo)&(res<=hi))
 a=x[idx];b=y[idx];ca=a.mean(0);cb=b.mean(0)
 U,S,V=np.linalg.svd((a-ca).T@(b-cb));D=np.eye(3);D[-1,-1]=np.linalg.det(U@V)
 rowrot=U@D@V
 rot=Rotation.from_matrix(rowrot.T)
 slerp=Slerp([0,1],Rotation.concatenate([Rotation.identity(),rot]))
 domains.append((idx,ca,cb,slerp))
def target(t):
 z=(1-t)*x+t*y
 for idx,ca,cb,sl in domains:
  z[idx]=(x[idx]-ca)@sl([t]).as_matrix()[0].T+(1-t)*ca+t*cb
 return z
def accumulate(g,p,v):
 for d in range(3):
  g[:,d]+=np.bincount(p[:,0],weights=v[:,d],minlength=n)
  g[:,d]-=np.bincount(p[:,1],weights=v[:,d],minlength=n)
def pairterm(z,p,goal,weight,g,repel=False):
 v=z[p[:,0]]-z[p[:,1]]
 l=np.maximum(np.linalg.norm(v,axis=1),1e-10)
 diff=l-goal
 if repel:diff=np.minimum(diff,0)
 accumulate(g,p,(2*weight*diff/l)[:,None]*v)
 return weight*np.sum(diff*diff)
frames=[];stats=[]
for t in np.linspace(0,1,24):
 goal=target(t)
 if t==0:z=x.copy()
 elif t==1:z=y.copy()
 else:
  z=goal.copy()
  for outer in range(2):
   pairs=cKDTree(z).query_pairs(3.5,output_type='ndarray')
   pairs=pairs[np.abs(res[pairs[:,0]]-res[pairs[:,1]])>1]
   def fun(flat):
    q=flat.reshape(n,3);g=.2*(q-goal)
    f=.1*np.sum((q-goal)**2)
    f+=pairterm(q,ij,(1-t)*bx+t*by,3000,g)
    f+=pairterm(q,ang,(1-t)*ax+t*ay,100,g)
    if len(pairs):f+=pairterm(q,pairs,2.1,150,g,True)
    return float(f),g.ravel()
   opt=minimize(fun,z.ravel(),jac=True,method='L-BFGS-B',
                options={'maxiter':300,'ftol':1e-10,'maxcor':12})
   z=opt.x.reshape(n,3)
 frames.append(z)
 lens=lengths(z,ij);flags=(np.abs(lens-bx)/bx>.2)|(lens>2)
 close=cKDTree(z).query_pairs(2.0,output_type='ndarray')
 clashes=int(np.sum(np.abs(res[close[:,0]]-res[close[:,1]])>1)) if len(close) else 0
 stats.append({'t':float(t),'flagged_bonds':int(flags.sum()),'clashes_under_2A':clashes})
 print('frame',len(frames),stats[-1],flush=True)
frames=np.array(frames)
np.savez_compressed(P/'assets/adk_relaxed_heavy.npz',coordinates=frames,
                    residue=np.array([k[0] for k in keys]),atom=np.array([k[1] for k in keys]))
ca=[i for i,k in enumerate(keys) if k[1]=='CA']
with (P/'assets/adk_relaxed_ca.pdb').open('w') as f:
 for m,coords in enumerate(frames,1):
  f.write(f'MODEL     {m:4d}\n')
  for j,i in enumerate(ca,1):
   k=keys[i];r=base.a[(' ',k[0],' ')];v=coords[i]
   f.write(f'ATOM  {j:5d}  CA  {r.resname:3s} A{k[0]:4d}    {v[0]:8.3f}{v[1]:8.3f}{v[2]:8.3f}{1.:6.2f}{0.:6.2f}           C\n')
  f.write('ENDMDL\n')
 f.write('END\n')
out={'method':'domain SLERP targets with numerical bond/angle and short-distance restraints; illustrative optimization, no solvent or dynamics',
 'heavy_atoms':n,'frames':24,'per_frame':stats,
 'max_adjacent_CA_A':float(np.linalg.norm(np.diff(frames[:,ca],axis=0),axis=2).max()),
 'limitations':'No physical pathway or kinetic validation; inspect residual flags and endpoints.'}
(P/'reports/adk-relaxed-metrics.json').write_text(json.dumps(out,indent=2))
