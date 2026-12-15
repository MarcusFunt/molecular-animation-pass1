"""Extract C-alpha display coordinates driven by the actual saved ProteinBlender controllers."""
import bpy,sys,json
from pathlib import Path
src,out=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=src)
s=bpy.context.scene
root=bpy.data.objects['AdK']
controllers=[bpy.data.objects['AdK_domain_Controller'],bpy.data.objects['AdK_domain_two_Controller']]
s.frame_set(1)
at=root.data.attributes
base={}
for i,v in enumerate(root.data.vertices):
 if at['is_alpha_carbon'].data[i].value:
  r=int(at['res_id'].data[i].value)
  base[r]=root.matrix_world@v.co
ids=sorted(base);assert len(ids)==214
initial=[o.matrix_world.copy() for o in controllers]
pivots=[list(m.translation*100) for m in initial]
frames=[]
for f in range(47):
 t=f/2
 s.frame_set(1+int(t),subframe=t-int(t))
 delta=[o.matrix_world@inv.inverted() for o,inv in zip(controllers,initial)]
 q=[]
 for r in ids:
  v=delta[0]@base[r] if r<=29 else delta[1]@base[r] if r<=59 else base[r]
  q.append(list(v*100))
 frames.append(q)
assert max(abs(frames[0][i][j]-frames[-1][i][j]) for i in range(29) for j in range(3))>1
report={'xyz':frames,'residue':ids,'groups':[2 if r<=29 else 1 if r<=59 else 0 for r in ids],
 'pivots':pivots,'classification':'C-alpha display driven by actual saved ProteinBlender controller transforms. Original frame 1–24, including half-frame evaluations. Rigid selections; linker geometry is not constrained.',
 'units':'Angstrom-equivalent display coordinates, source Blender units multiplied by 100',
 'source_frame_map':[1+f/2 for f in range(47)]}
Path(out).write_text(json.dumps(report,separators=(',',':'),allow_nan=False),encoding='utf-8')
print('PASS extracted original controller transforms',len(frames),len(ids))
