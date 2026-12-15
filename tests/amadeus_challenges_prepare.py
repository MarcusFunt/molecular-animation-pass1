"""Independent tests of AmadeusBio's structure, morph and timeline modules."""
from pathlib import Path
import sys,json
import numpy as np
from Bio.PDB import PDBParser
P=Path(r'D:\projects\molecular-animation\pass1')
sys.path.insert(0,str(P/'repositories/Molecular_Animation'))
from molanim import structure as st,morph,timeline
a=st.first_conformer(st.read_mmcif(P/'assets/4AKE.cif')[0])
b=st.first_conformer(st.read_mmcif(P/'assets/1AKE.cif')[0])
a=st.select(a,a['chain']=='A');b=st.select(b,b['chain']=='A')
key=lambda t,i:(int(t['resi'][i]),str(t['name'][i]))
m=st.match_states(a,b,key,key)
core=m['matched'] & (m['name']=='CA') & ((m['resi']<=29)|((m['resi']>=60)&(m['resi']<=121))|(m['resi']>=160))
R,t=st.kabsch(m['end'][core],m['start'][core])
end=m['end']@R.T+t
mask=m['matched'] & (m['resi']>=30) & (m['resi']<=59)
sub=st.select(a,mask)
x=m['start'][mask];y=end[mask]
edges=st.bonds(sub,xyz=x)
assert len(x)>150 and len(edges)>100
frames=np.asarray(morph.morph(x,y,edges,np.ones(len(x),bool),steps=23))
assert np.isfinite(frames).all() and np.allclose(frames[0],x) and np.allclose(frames[-1],y)
ca=sub['name']=='CA'
np.savez_compressed(P/'assets/amadeus_morph.npz',xyz=frames[:,ca])
pivot=x[np.flatnonzero(ca)[0]]
def turn(angle):
    c,s=np.cos(angle),np.sin(angle)
    rot=np.array([[c,-s,0],[s,c,0],[0,0,1]])
    return (x-pivot)@rot.T+pivot
hinge=np.array([turn(t*.35) for t in np.linspace(0,1,24)])
np.savez_compressed(P/'assets/amadeus_hinge.npz',xyz=hinge[:,ca])
keys=[(1,0.),(49,2*np.pi),(97,4*np.pi)]
angles=[a*(1-u)+b*u for _,((a,b,u),) in timeline.keyed(keys,{},97)]
cycle=np.array([turn(v) for v in angles])
assert np.max(np.abs(cycle[0]-cycle[48]))<1e-8 and np.max(np.abs(cycle[0]-cycle[96]))<1e-8
np.savez_compressed(P/'assets/amadeus_cycle.npz',xyz=cycle[:-1,ca])
models=list(PDBParser(QUIET=True).get_structure('f03',str(P/'assets/f03_proteinmotion.pdb')))
f03=np.array([[at.coord for at in model.get_atoms() if at.name=='CA'] for model in models])
assert len(f03)==24 and np.isfinite(f03).all()
np.savez_compressed(P/'assets/amadeus_f03.npz',xyz=f03)
(P/'reports/amadeus-challenges.json').write_text(json.dumps({
 'domain_heavy_atoms':len(x),'domain_ca':int(ca.sum()),'inferred_bonds':len(edges),
 'morph_max_bond_deviation_A':float(morph.max_bond_deviation(frames,edges)),
 'hinge_pivot_error_A':float(np.max(np.abs(np.linalg.norm(hinge[-1]-pivot,axis=1)-np.linalg.norm(hinge[0]-pivot,axis=1)))),
 'cycle_boundary_error_A':float(np.max(np.abs(cycle[0]-cycle[48]))),
 'f03_frames':len(f03),'f03_ca':f03.shape[1],
 'limits':'F02 isolated domain; illustrative hinge/cycle. No linkers or motor contact validated. F03 DIMS samples.'},indent=2))
print('Amadeus native module challenges prepared')
