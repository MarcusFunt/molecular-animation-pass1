"""Two periodic rotations in the independent ProteinMotion backend."""
from pathlib import Path
import json
import numpy as np
from proteinmotion import Protein,ProteinScene,Rotate
P=Path(r'D:\projects\molecular-animation\pass1')
class Test(ProteinScene):
    def construct(self):
        p=Protein.from_file(str(P/'assets/1UBQ.pdb')).cartoon(color='#56d8c0').center()
        original_r=p.orientation.copy()
        original_pos=p.position.copy()
        check=Rotate(p,2*np.pi,axis=(0,0,1),rate_func='linear')
        check.bind()
        check.apply(1)
        err=float(max(np.max(np.abs(p.orientation-original_r)),np.max(np.abs(p.position-original_pos))))
        assert err<1e-4,err
        check.apply(0)
        (P/'reports/proteinmotion-cycle.json').write_text(json.dumps({
            'period_seconds':2,'cycles':2,'fps':24,'boundary_error':err,
            'classification':'rigid rotation; contact tested separately in Blender rotor'},indent=2))
        self.add(p);self.camera.frame(p,margin=1.2,aspect=self.width/self.height)
        self.play(Rotate(p,2*np.pi,axis=(0,0,1),rate_func='linear'),run_time=2)
        self.play(Rotate(p,2*np.pi,axis=(0,0,1),rate_func='linear'),run_time=2)
Test(width=640,height=360,fps=24).render(str(P/'renders/proteinmotion_cycle.mp4'))
