from pathlib import Path
from Bio.PDB.MMCIF2Dict import MMCIF2Dict
import json,numpy as np,hashlib
P=Path(r'D:\projects\molecular-animation\pass1')
out={}
for name,filename in [('F04','4ZG4.cif'),('F05','8H9T-assembly1.cif')]:
 path=P/'assets'/filename;d=MMCIF2Dict(str(path))
 def col(k): return d.get(k,[])
 ids=col('_atom_site.label_asym_id');atoms=col('_atom_site.label_atom_id')
 seq=col('_atom_site.label_seq_id');xs=col('_atom_site.Cartn_x');ys=col('_atom_site.Cartn_y');zs=col('_atom_site.Cartn_z')
 ents=dict(zip(col('_entity.id'),col('_entity.pdbx_description')))
 asym=dict(zip(col('_struct_asym.id'),col('_struct_asym.entity_id')))
 chains={}
 for ch,atom,res,x,y,z in zip(ids,atoms,seq,xs,ys,zs):
  if atom!='CA' or res in ('.','?'):continue
  chains.setdefault(ch,[]).append([int(res),float(x),float(y),float(z)])
 assert chains
 desc={ch:ents.get(asym.get(ch,''),'unknown') for ch in chains}
 if name=='F04':
  candidates=[ch for ch in chains if 'myosin' in desc[ch].lower() and len(chains[ch])>100]
  if not candidates:raise RuntimeError('No myosin heavy chain identified: '+str(desc))
  chosen=max(candidates,key=lambda ch:len(chains[ch]))
  selected={chosen:chains[chosen]}
 else:selected=chains
 coords=[{'chain':ch,'residue':r,'xyz':[x,y,z]} for ch,rows in selected.items() for r,x,y,z in rows]
 assert np.isfinite(np.array([c['xyz'] for c in coords])).all()
 (P/'assets'/f'{name}-ca.json').write_text(json.dumps(coords))
 out[name]={'file':filename,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
  'all_atom_rows':len(ids),'ca_count':len(coords),'chains':desc,'selected_chains':list(selected),
  'assembly':'deposited asymmetric unit' if name=='F04' else 'RCSB biological assembly 1'}
(P/'reports'/'fixture-inventory.json').write_text(json.dumps(out,indent=2))
print({k:(v['all_atom_rows'],v['ca_count'],v['selected_chains'][:6]) for k,v in out.items()})
