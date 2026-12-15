"""Screen standard protein heavy-atom bonds along the F02 linear interpolation."""
from pathlib import Path
import json
import numpy as np
from Bio.PDB import MMCIFParser,Superimposer
P=Path(__file__).resolve().parents[1]
parser=MMCIFParser(QUIET=True)
a=parser.get_structure('a',str(P/'assets/4AKE.cif'))[0]['A']
b=parser.get_structure('b',str(P/'assets/1AKE.cif'))[0]['A']
def atoms(chain):
 return {(r.id[1],x.name):x for r in chain if r.id[0]==' ' for x in r
         if x.element not in ('H','D') and x.is_disordered()!=2}
A,B=atoms(a),atoms(b); keys=sorted(set(A)&set(B)); ix={k:i for i,k in enumerate(keys)}
core=[k for k in keys if k[1]=='CA' and (1<=k[0]<=29 or 60<=k[0]<=121 or 160<=k[0]<=214)]
sup=Superimposer();sup.set_atoms([A[k] for k in core],[B[k] for k in core])
rot,tr=sup.rotran
x=np.array([A[k].coord for k in keys]);y=np.array([B[k].coord@rot+tr for k in keys])
# Each path lists bonded heavy atoms. Nonstandard residues and disulfides are excluded.
side={'ALA':'CA-CB','ARG':'CA-CB-CG-CD-NE-CZ-NH1 CZ-NH2',
'ASN':'CA-CB-CG-OD1 CG-ND2','ASP':'CA-CB-CG-OD1 CG-OD2','CYS':'CA-CB-SG',
'GLN':'CA-CB-CG-CD-OE1 CD-NE2','GLU':'CA-CB-CG-CD-OE1 CD-OE2','GLY':'',
'HIS':'CA-CB-CG-ND1-CE1-NE2-CD2-CG','ILE':'CA-CB-CG1-CD1 CB-CG2',
'LEU':'CA-CB-CG-CD1 CG-CD2','LYS':'CA-CB-CG-CD-CE-NZ',
'MET':'CA-CB-CG-SD-CE','PHE':'CA-CB-CG-CD1-CE1-CZ-CE2-CD2-CG',
'PRO':'CA-CB-CG-CD-N','SER':'CA-CB-OG','THR':'CA-CB-OG1 CB-CG2',
'TRP':'CA-CB-CG-CD1-NE1-CE2-CD2-CG CD2-CE3-CZ3-CH2-CZ2-CE2',
'TYR':'CA-CB-CG-CD1-CE1-CZ-CE2-CD2-CG CZ-OH','VAL':'CA-CB-CG1 CB-CG2'}
bonds=set()
def add(k,l):
 if k in ix and l in ix:bonds.add(tuple(sorted((ix[k],ix[l]))))
for r in a:
 n=r.id[1]
 if r.id[0]!=' ' or r.resname not in side:continue
 for path in ('N-CA-C-O CA-C-OXT '+side[r.resname]).split():
  parts=path.split('-')
  for u,v in zip(parts,parts[1:]):add((n,u),(n,v))
 if (n+1,'N') in ix:add((n,'C'),(n+1,'N'))
ij=np.array(sorted(bonds));assert len(ij)>1000
frames=np.array([(1-t)*x+t*y for t in np.linspace(0,1,24)])
lengths=np.linalg.norm(frames[:,ij[:,0]]-frames[:,ij[:,1]],axis=2)
ref=lengths[0];rel=np.abs(lengths-ref)/ref
endpoint=(rel[-1]>.2)|(lengths[-1]>2)
interior=(rel[1:-1]>.2)|(lengths[1:-1]>2)
new=interior & ~endpoint[None,:]
out={'frames':24,'standard_heavy_atom_bonds':len(ij),'thresholds':'absolute change >20% from 4AKE or length >2 A',
     'endpoint_flagged_bonds':int(endpoint.sum()),'intermediate_flagged_bond_frames':int(interior.sum()),
     'intermediate_flagged_bond_frames_excluding_flagged_endpoints':int(new.sum()),
     'max_relative_change':float(rel.max()),'max_length_A':float(lengths.max()),
     'exclusions':'Missing atoms, nonstandard residues, ligands, disulfides, hydrogens and other nonstandard bonds.',
     'interpretation':'Linear interpolation screening only. Flags require investigation; no physical pathway validated.'}
(P/'reports/adk-covalent-screen.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
