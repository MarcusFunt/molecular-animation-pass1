from pathlib import Path
import json
import numpy as np
from scipy.spatial.distance import pdist, squareform

root=Path(__file__).resolve().parents[1]
file=root/'repositories/cellpack/out/spheres_in_a_box/spheresSST/results_spheres_in_a_box_default_1.0.0_seed_0.simularium'
doc=json.loads(file.read_text(encoding='utf-8'))
box=doc['trajectoryInfo']['size']
extent=np.array([box[k] for k in ('x','y','z')],float)
raw=np.asarray(doc['spatialData']['bundleData'][0]['data'],float)
assert raw.size%11==0
agents=raw.reshape(-1,11)
assert len(agents)>=10 and np.isfinite(agents).all()
assert np.all(agents[:,0]==1000) and np.all(agents[:,10]==0)
pos=agents[:,3:6]; rad=agents[:,9]
assert np.all(rad>0)
center_margin=extent/2-np.abs(pos)
surface_margin=center_margin-rad[:,None]
gap=squareform(pdist(pos))-rad[:,None]-rad[None,:]
np.fill_diagonal(gap,np.inf)
# The upstream recipe permits spheres to cross its center-placement box.
# A padded display volume contains the complete spheres without altering data.
padding=float(rad.max())
padded_margin=surface_margin+padding
out={'source':str(file),'count':len(agents),'box_size':extent.tolist(),
     'units':doc['trajectoryInfo']['spatialUnits'],
     'minimum_center_margin':float(center_margin.min()),
     'fully_contained_in_original_box':int(np.all(surface_margin>=-1e-4,axis=1).sum()),
     'minimum_surface_margin_original_box':float(surface_margin.min()),
     'original_box_crossing_count':int(np.any(surface_margin < -1e-4,axis=1).sum()),
     'minimum_surface_gap':float(gap.min()),
     'overlapping_pairs':int(np.sum(np.triu(gap < -1e-4,1))),
     'display_padding_each_side':padding,'minimum_padded_surface_margin':float(padded_margin.min()),
     'limitation':'The example constrains centers to the original box. Some spheres cross its faces.'}
(root/'reports/cellpack-geometry.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2))
assert center_margin.min()>=-1e-4 and padded_margin.min()>=-1e-4
assert out['fully_contained_in_original_box']>=10 and out['overlapping_pairs']==0
