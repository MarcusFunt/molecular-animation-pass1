from pathlib import Path
import shutil,json,numpy as np
import MDAnalysis as mda
from MDAnalysisTests.datafiles import PSF,DCD
P=Path(r'D:\projects\molecular-animation\pass1')
u=mda.Universe(PSF,DCD);indices=np.rint(np.linspace(0,len(u.trajectory)-1,24)).astype(int)
shutil.copy2(PSF,P/'assets'/'f03.psf')
u.trajectory[0]
with mda.Writer(str(P/'assets'/'f03.pdb'),n_atoms=u.atoms.n_atoms) as w: w.write(u.atoms)
with mda.Writer(str(P/'assets'/'f03_24.dcd'),n_atoms=u.atoms.n_atoms) as w:
 for i in indices:
  u.trajectory[int(i)];w.write(u.atoms)
(P/'reports'/'f03-mapping.json').write_text(json.dumps({'source_psf':PSF,'source_dcd':DCD,'source_frames':indices.tolist(),'output_frames':24},indent=2))
print('PASS F03 24 ordered frames',indices.tolist())
