from pathlib import Path
from proteinmotion import Protein,ProteinScene,PlayTrajectory
P=Path(r'D:\projects\molecular-animation\pass1')
class F03(ProteinScene):
    def construct(self):
        p=Protein.from_file(str(P/'assets/f03_proteinmotion.pdb')).cartoon().center()
        assert len(p.trajectory)==24, len(p.trajectory)
        self.add(p)
        self.camera.frame(p,margin=1.2,aspect=self.width/self.height)
        self.play(PlayTrajectory(p,start=0,end=23),run_time=1)
F03(width=640,height=360,fps=24).render(str(P/'renders/proteinmotion_f03.mp4'))
