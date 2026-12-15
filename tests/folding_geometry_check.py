from pathlib import Path
import json,numpy as np,MDAnalysis as mda
from MDAnalysis.lib.distances import minimize_vectors
P=Path(r'D:\projects\molecular-animation\pass1')
d=json.loads((P/'reports/chignolin-segment.json').read_text())
u=mda.Universe(str(P/'assets/chignolin/nvt_prod_2.tpr'),str(P/'assets/chignolin/nvt_prod_2.xtc'))
ca=u.select_atoms('protein and name CA')
out=[]
for sample in d['samples']:
 ts=u.trajectory[sample['frame']]
 raw=ca.positions.astype(float)
 dx=minimize_vectors(np.diff(raw,axis=0),ts.dimensions)
 aligned=np.array(sample['ca_A'])
 lens=np.linalg.norm(np.diff(aligned,axis=0),axis=1)
 source=np.linalg.norm(dx,axis=1)
 out.append({'frame':sample['frame'],'box':ts.dimensions.tolist(),'min_ca_distance_A':float(lens.min()),
  'max_ca_distance_A':float(lens.max()),'source_min':float(source.min()),'source_max':float(source.max()),
  'max_reconstruction_distance_error_A':float(np.max(np.abs(lens-source)))})
assert max(x['max_reconstruction_distance_error_A'] for x in out)<1e-4
assert max(x['max_ca_distance_A'] for x in out)<4.2
(P/'reports/folding-geometry-check.json').write_text(json.dumps(out,indent=2))
print('max error',max(x['max_reconstruction_distance_error_A'] for x in out),
      'max CA length',max(x['max_ca_distance_A'] for x in out),'box',out[0]['box'])