from Bio.PDB import MMCIFParser,Superimposer
from pathlib import Path
import numpy as np,json
p=Path(r'D:\projects\molecular-animation\pass1')
parse=MMCIFParser(QUIET=True)
a=parse.get_structure('a',str(p/'assets'/'4AKE.cif'))[0]['A']
b=parse.get_structure('b',str(p/'assets'/'1AKE.cif'))[0]['A']
def atoms(chain):
 return {(r.id[1],x.name):x for r in chain if r.id[0]==' ' for x in r if x.element not in ('H','D')}
A,B=atoms(a),atoms(b);keys=sorted(set(A)&set(B))
core=[k for k in keys if k[1]=='CA' and (1<=k[0]<=29 or 60<=k[0]<=121 or 160<=k[0]<=214)]
sup=Superimposer();sup.set_atoms([A[k] for k in core],[B[k] for k in core]);rot,trans=sup.rotran
x=np.array([A[k].coord for k in keys]);y=np.array([B[k].coord@rot+trans for k in keys]);ix={k:i for i,k in enumerate(keys)}
pairs=[(ix[(n,'C')],ix[(n+1,'N')]) for n in range(1,214) if (n,'C') in ix and (n+1,'N') in ix]
all_d=np.array([[np.linalg.norm((x[i]*(1-t)+y[i]*t)-(x[j]*(1-t)+y[j]*t)) for i,j in pairs] for t in np.linspace(0,1,24)])
lengths=all_d[0];ratios=all_d/lengths
mid=all_d[1:-1]
d={'matched_heavy_atoms':len(keys),'peptide_bonds_checked':len(pairs),'alignment_rmsd_A':float(sup.rms),'start_max_bond_A':float(all_d[0].max()),'end_max_bond_A':float(all_d[-1].max()),'intermediate_max_bond_A':float(mid.max()),'intermediate_bonds_gt_2A':int((mid>2).sum()),'intermediate_bonds_gt_20pct_start':int((ratios[1:-1]>1.2).sum()),'limitations':'linear interpolation; peptide backbone C-N bonds only; other covalent bonds, side chains, clashes and excluded atoms not validated'}
(p/'reports'/'adk_heavy_atom_metrics.json').write_text(json.dumps(d,indent=2));print(json.dumps(d,indent=2))
