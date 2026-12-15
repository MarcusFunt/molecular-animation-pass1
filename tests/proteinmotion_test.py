from pathlib import Path
from proteinmotion import Protein,ProteinScene,Rotate
import numpy as np
class Test(ProteinScene):
 def construct(self):
  p=Protein.from_file(str(Path(__file__).resolve().parents[1] / 'assets/1UBQ.pdb')).cartoon(color='#56d8c0').center()
  self.add(p);self.camera.frame(p,margin=1.2,aspect=self.width/self.height)
  self.play(Rotate(p,np.pi/2),run_time=1)
Test(width=640,height=360,fps=24).render(str(Path(__file__).resolve().parents[1] / 'renders/proteinmotion.mp4'))
