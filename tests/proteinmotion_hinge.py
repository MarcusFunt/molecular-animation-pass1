"""Test-specific domain rotation in ProteinMotion; illustrative, no physical linker model."""
from pathlib import Path
import json
import numpy as np
from scipy.spatial.transform import Rotation
from proteinmotion import Protein,ProteinScene
from proteinmotion.animation import Animation
P=Path(r'D:\projects\molecular-animation\pass1')
class Hinge(Animation):
    channels=frozenset({'geometry'})
    def bind(self):
        super().bind()
        p=self.target
        self.start=p.positions.copy()
        self.ids=p.select(chain='A',residue_range=(30,59)).atom_indices
        self.pivot=p.positions[p.select(chain='A',residues=30,atoms='CA').atom_indices[0]].copy()
        assert len(self.ids)>10
    def apply(self,alpha):
        xyz=self.start.copy()
        rot=Rotation.from_rotvec(np.array([0,0,0.35*alpha])).as_matrix()
        xyz[self.ids]=(self.start[self.ids]-self.pivot)@rot.T+self.pivot
        self.target._pair(xyz,xyz,0)
class Test(ProteinScene):
    def construct(self):
        p=Protein.from_file(str(P/'assets/4AKE.cif')).cartoon().center()
        h=Hinge(p)
        h.bind()
        h.apply(1)
        end=p.positions.copy()
        before=h.start[h.ids]-h.pivot
        after=end[h.ids]-h.pivot
        err=float(np.max(np.abs(np.linalg.norm(before,axis=1)-np.linalg.norm(after,axis=1))))
        moved=float(np.max(np.linalg.norm(end-h.start,axis=1)))
        assert err<1e-4 and moved>0.1
        h.apply(0)
        (P/'reports/proteinmotion-hinge.json').write_text(json.dumps({
            'selected_atoms':len(h.ids),'pivot_A':h.pivot.tolist(),
            'max_radius_error_A':err,'max_displacement_A':moved,
            'classification':'illustrative rigid domain; linkers not constrained'},indent=2))
        self.add(p);self.camera.frame(p,margin=1.2,aspect=self.width/self.height)
        self.play(Hinge(p),run_time=1)
Test(width=640,height=360,fps=24).render(str(P/'renders/proteinmotion_hinge.mp4'))
