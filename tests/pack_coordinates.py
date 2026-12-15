from pathlib import Path
import json,numpy as np
p=Path(__file__).resolve().parents[1]
d=json.loads((p/'repositories/cellpack/out/spheres_in_a_box/spheresSST/results_spheres_in_a_box_default_1.0.0_seed_0.simularium').read_text())
a=np.asarray(d['spatialData']['bundleData'][0]['data']).reshape(-1,11)
print('trajectory',d['trajectoryInfo'])
print('min max mean positions',a[:,3:6].min(0),a[:,3:6].max(0),a[:,3:6].mean(0))
print('radii',np.unique(a[:,9],return_counts=True))
print('first',a[:3])
print((p/'repositories/cellpack/examples/recipes/v2/spheres_in_a_box.json').read_text()[:6000])
