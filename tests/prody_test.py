from prody import parsePDB, ANM
import numpy as np,json
from pathlib import Path
p=Path(r'D:\projects\molecular-animation\pass1')
atoms=parsePDB(str(p/'assets'/'1UBQ.pdb'),subset='ca')
anm=ANM('ubiquitin'); anm.buildHessian(atoms); anm.calcModes(n_modes=5)
v=anm[0].getArray()
assert np.isfinite(v).all() and np.linalg.norm(v)>0
np.save(p/'reports'/'prody_mode1.npy',v)
d={'ca_count':atoms.numAtoms(),'modes':len(anm),'eigenvalue_first':float(anm.getEigvals()[0]),'norm':float(np.linalg.norm(v)),'caveat':'normal modes are a model, not validated biological mechanism'}
(p/'reports'/'prody-result.json').write_text(json.dumps(d,indent=2));print(json.dumps(d))
