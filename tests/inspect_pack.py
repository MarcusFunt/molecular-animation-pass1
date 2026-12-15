from pathlib import Path
import json
P=Path(r'D:\projects\molecular-animation\pass1')
f=P/'repositories/cellpack/out/spheres_in_a_box/spheresSST/results_spheres_in_a_box_default_1.0.0_seed_0.simularium'
d=json.loads(f.read_text())
print('keys',list(d))
for k,v in d.items():
 print(k, type(v).__name__,list(v)[:20] if isinstance(v,dict) else len(v) if isinstance(v,list) else str(v)[:100])
s=d['spatialData'];print('spatial keys',list(s));print('first',str(s['bundleData'][0])[:1600])
print('traj',str(d.get('trajectoryInfo'))[:1600])
