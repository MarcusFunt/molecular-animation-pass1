import json, traceback, os
from pathlib import Path
out=Path(str(Path(__file__).resolve().parents[1] / 'reports/science-test-results.json'))
result={}
def run(name, fn):
 try: result[name]={'status':'passed','details':fn()}
 except Exception as e: result[name]={'status':'failed','error':str(e),'traceback':traceback.format_exc()}
def dynamics():
 import MDAnalysis as mda, mdtraj as md
 import numpy as np
 from MDAnalysisTests.datafiles import PSF,DCD
 u=mda.Universe(PSF,DCD)
 atoms=u.select_atoms('protein and name CA')
 values=[]
 for ts in u.trajectory:
  values.append(float(np.linalg.norm(atoms.positions[0]-atoms.positions[-1])))
 t=md.load_dcd(DCD,top=PSF)
 rms=md.rmsd(t,t,0)
 assert len(values)>=24 and len(rms)==len(values) and np.isfinite(rms).all() and np.isfinite(values).all()
 return {'frames':len(values),'ca_end_to_end_angstrom_first':values[0],'last':values[-1],'rmsd_nm_last':float(rms[-1]),'psf':PSF,'trajectory':DCD}
def alignment():
 import numpy as np
 from scipy.spatial.transform import Rotation
 x=np.array([[0.,0.,0.],[1,0,0],[0,1,0],[0,0,1]])
 R=Rotation.from_euler('z',40,degrees=True).as_matrix(); y=x@R+np.array([2,3,4])
 a=x-x.mean(0); b=y-y.mean(0); u,s,vt=np.linalg.svd(a.T@b); fit=a@u@vt
 err=float(np.max(np.abs(fit-b))); assert err<1e-5
 return {'max_error':err}
run('MDAnalysis_and_MDTraj_trajectory',dynamics)
run('numpy_scipy_alignment',alignment)
out.write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
