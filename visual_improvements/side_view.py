"""Orthogonal diagnostic view of a saved Pass 1 display scene."""
import bpy,sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Vector, Quaternion
blend,datafile,outdir,kind=sys.argv[sys.argv.index('--')+1:]
out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
d=json.loads(Path(datafile).read_text(encoding='utf-8'))
xyz=np.asarray(d['f03']['xyz'] if kind=='f03' else d['constrained'])*.1
bpy.ops.wm.open_mainfile(filepath=blend)
s=bpy.context.scene;c=s.camera
old=c.rotation_quaternion.copy()
center=c.location-old@Vector((0,0,60))
rot=old@Quaternion((0,1,0),math.pi/2)
inv=rot.inverted()
points=[inv@(Vector(q)-center) for q in xyz.reshape(-1,3)]
xmin=min(q.x for q in points);xmax=max(q.x for q in points)
ymin=min(q.y for q in points);ymax=max(q.y for q in points)
center+=rot@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0))
c.rotation_mode='QUATERNION';c.rotation_quaternion=rot;c.location=center+rot@Vector((0,0,60))
c.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*16/9)*1.25
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'side.blend'))
for f in range(1,48):
    s.frame_set(f);s.render.filepath=str(out/f'frame_{f:04d}.png')
    bpy.ops.render.render(write_still=True)
print('PASS orthogonal view',kind)
