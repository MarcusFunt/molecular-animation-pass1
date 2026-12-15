from pathlib import Path
import csv,json
import numpy as np
import MDAnalysis as mda,mdtraj as md
from MDAnalysisTests.datafiles import PSF,DCD
P=Path(__file__).resolve().parents[1]
u=mda.Universe(PSF,DCD);sel=u.select_atoms('protein and name CA')
t=md.load_dcd(DCD,top=PSF); idx=t.topology.select('protein and name CA')
assert len(sel)==len(idx)>0 and np.array_equal(sel.indices,idx)
rms=md.rmsd(t,t,0,atom_indices=idx)*10
base=None;rows=[]
for ts in u.trajectory:
 pos=sel.positions.astype(float)
 if base is None:base=pos.copy()
 x=pos-pos.mean(0);y=base-base.mean(0)
 U,S,V=np.linalg.svd(x.T@y);D=np.eye(3);D[-1,-1]=np.linalg.det(U@V)
 fit=x@U@D@V
 val=np.sqrt(np.mean(np.sum((fit-y)**2,axis=1)))
 rows.append((ts.frame,float(np.linalg.norm(pos[0]-pos[-1])),float(val),float(rms[ts.frame])))
assert len(rows)>=24 and np.isfinite(rows).all()
err=max(abs(r[2]-r[3]) for r in rows)
assert err<0.02,err
with (P/'reports/trajectory-analysis.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['frame','CA_end_to_end_A','MDA_Kabsch_CA_RMSD_A','MDTraj_CA_RMSD_A']);w.writerows(rows)
out={'frames':len(rows),'ca_count':len(sel),'maximum_rmsd_difference_A':err,
     'alignment':'protein CA atoms, least-squares fit to frame 0','source':'MDAnalysisTests PSF/DCD, DIMS'}
(P/'reports/trajectory-csv-check.json').write_text(json.dumps(out,indent=2));print(out)
