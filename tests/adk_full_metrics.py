"""Screen the illustrative F02 interpolation. These checks do not validate a pathway."""
from pathlib import Path
import json
import numpy as np
from scipy.spatial import cKDTree
from Bio.PDB import MMCIFParser, Superimposer
P=Path(r'D:\projects\molecular-animation\pass1')
parse=MMCIFParser(QUIET=True)
a=parse.get_structure('open',str(P/'assets/4AKE.cif'))[0]['A']
b=parse.get_structure('closed',str(P/'assets/1AKE.cif'))[0]['A']
def atoms(chain):
    return {(r.id[1],x.name):x for r in chain if r.id[0]==' ' for x in r
            if x.element not in ('H','D') and x.is_disordered()!=2}
A,B=atoms(a),atoms(b)
keys=sorted(set(A)&set(B))
core=[k for k in keys if k[1]=='CA' and (1<=k[0]<=29 or 60<=k[0]<=121 or 160<=k[0]<=214)]
sup=Superimposer();sup.set_atoms([A[k] for k in core],[B[k] for k in core])
rot,trans=sup.rotran
x=np.array([A[k].coord for k in keys]);y=np.array([B[k].coord@rot+trans for k in keys])
idx={k:i for i,k in enumerate(keys)}
res=np.array([k[0] for k in keys])
ca=np.array([i for i,k in enumerate(keys) if k[1]=='CA'])
frames=np.array([(1-t)*x+t*y for t in np.linspace(0,1,24)])
clashes=[]
for frame in frames:
    pairs=cKDTree(frame).query_pairs(2.0,output_type='ndarray')
    clashes.append(sum(abs(res[i]-res[j])>1 for i,j in pairs))
links=[(idx[(n,'C')],idx[(n+1,'N')]) for n in range(1,214) if (n,'C') in idx and (n+1,'N') in idx]
bond=np.array([[np.linalg.norm(f[i]-f[j]) for i,j in links] for f in frames])
step=np.linalg.norm(np.diff(frames[:,ca],axis=0),axis=2)
domains={}
for name,lo,hi in [('NMP',30,59),('LID',122,159),('core',1,214)]:
    sel=[i for i in ca if lo<=res[i]<=hi and (name!='core' or keys[i] in core)]
    domains[name]={'ca_count':len(sel),'centroid_displacement_A':float(np.linalg.norm(y[sel].mean(0)-x[sel].mean(0)))}
linker=[i for i in ca if any(abs(res[i]-n)<=1 for n in (30,59,122,159))]
out={'matched_heavy_atoms':len(keys),'core_ca':len(core),'core_endpoint_rmsd_A':float(sup.rms),
     'frames':24,'domains':domains,'max_adjacent_CA_displacement_A':float(step.max()),
     'max_linker_CA_endpoint_displacement_A':float(np.linalg.norm(y[linker]-x[linker],axis=1).max()),
     'peptide_bonds_checked':len(links),'max_intermediate_peptide_bond_A':float(bond[1:-1].max()),
     'intermediate_peptide_bonds_over_2A':int((bond[1:-1]>2).sum()),
     'heavy_atom_pairs_under_2A_by_frame':[int(v) for v in clashes],
     'clash_definition':'Heavy atoms in residues separated by more than one, distance <2 A. Not a complete steric validation.',
     'limitations':'Linear interpolation between experimental endpoints is illustrative. No relaxation, solvent, side-chain optimization or physical pathway validation.'}
(P/'reports/adk-full-metrics.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))