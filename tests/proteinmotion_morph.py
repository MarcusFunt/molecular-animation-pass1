from pathlib import Path
from proteinmotion import Protein,ProteinScene,PlayTrajectory
class Transition(ProteinScene):
 def construct(self):
  p=Protein.from_file(str(Path(__file__).resolve().parents[1] / 'assets/adk_ca_morph_24.pdb')).cartoon().center()
  assert p.trajectory is not None
  self.add(p);self.camera.frame(p,margin=1.2,aspect=self.width/self.height)
  self.play(PlayTrajectory(p,start=0,end=23),run_time=1)
Transition(width=640,height=360,fps=24).render(str(Path(__file__).resolve().parents[1] / 'renders/proteinmotion_morph.mp4'))
