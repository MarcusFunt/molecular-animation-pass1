"""Convert the recorded F03 source frames to a ProteinMotion multi-model PDB."""
from pathlib import Path
import json
import MDAnalysis as mda
import numpy as np
P=Path(r'D:\projects\molecular-animation\pass1')
u=mda.Universe(str(P/'assets/f03.pdb'),str(P/'assets/f03_24.dcd'))
a=u.select_atoms('protein')
assert len(u.trajectory)==24 and len(a)>100
out=P/'assets/f03_proteinmotion.pdb'
with mda.Writer(str(out),n_atoms=len(a),multiframe=True) as writer:
    for ts in u.trajectory:
        assert np.isfinite(a.positions).all()
        writer.write(a)
assert out.stat().st_size>10000
(P/'reports/proteinmotion-f03-source.json').write_text(json.dumps({
    'source':'F03 f03.pdb and f03_24.dcd','frames':24,'atoms':len(a),
    'selection':'protein','mapping':'reports/f03-mapping.json',
    'classification':'DIMS transition path, sampled source order'},indent=2))
