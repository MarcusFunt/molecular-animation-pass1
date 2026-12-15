from Bio.PDB import PDBParser, MMCIFParser, Superimposer
from pathlib import Path
import numpy as np, json
from scipy.spatial.distance import pdist
base=Path(r'D:\projects\molecular-animation\pass1')
pdb=PDBParser(QUIET=True).get_structure('u',str(base/'assets/1UBQ.pdb'))
cif=MMCIFParser(QUIET=True).get_structure('u',str(base/'assets/1UBQ.cif'))
def count(s): return len(list(s.get_atoms())),len(list(s.get_residues())),[c.id for c in s.get_chains()]
assert count(pdb)==count(cif), (count(pdb),count(cif))
a=MMCIFParser(QUIET=True).get_structure('open',str(base/'assets/4AKE.cif'))[0]['A']
b=MMCIFParser(QUIET=True).get_structure('closed',str(base/'assets/1AKE.cif'))[0]['A']
A={r.id[1]:r['CA'] for r in a if r.id[0]==' ' and 'CA' in r}
B={r.id[1]:r['CA'] for r in b if r.id[0]==' ' and 'CA' in r}
keys=sorted(set(A)&set(B))
core=[k for k in keys if 1<=k<=29 or 60<=k<=121 or 160<=k<=214]
sup=Superimposer();sup.set_atoms([A[k] for k in core],[B[k] for k in core])
x=np.array([A[k].coord for k in keys]);rot,trans=sup.rotran;y=np.array([B[k].coord@rot+trans for k in keys])
frames=np.array([(1-t)*x+t*y for t in np.linspace(0,1,24)])
maxstep=float(np.max(np.linalg.norm(np.diff(frames,axis=0),axis=2)))
dst=base/'assets'/'adk_ca_morph_24.pdb'
with dst.open('w') as f:
 for i,coords in enumerate(frames,1):
  f.write(f'MODEL     {i:4d}\n')
  for j,(k,xyz) in enumerate(zip(keys,coords),1):
   r=a[(' ',k,' ')]
   f.write(f'ATOM  {j:5d}  CA  {r.resname:3s} A{k:4d}    {xyz[0]:8.3f}{xyz[1]:8.3f}{xyz[2]:8.3f}{1.:6.2f}{0.:6.2f}           C\n')
  f.write('ENDMDL\n')
 f.write('END\n')
summary={'1ubq_pdb_cif':count(pdb),'matched_CA':len(keys),'core_aligned_rmsd_A':float(sup.rms),'max_adjacent_CA_step_A':maxstep,'nonbonded_CA_under_2A_any_frame':int(max(np.sum(pdist(z)<2) for z in frames)),'limits':'CA-only linear interpolation; not observed pathway; no all-atom bond/linker validation; structures have different ligands','output':str(dst)}
(base/'reports'/'structure-morph-result.json').write_text(json.dumps(summary,indent=2)); print(json.dumps(summary,indent=2))
