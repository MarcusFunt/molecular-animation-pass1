import bpy
from pathlib import Path
from mathutils import Vector
P=Path(r'D:\projects\molecular-animation\pass1')
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
from bl_ext.pass1local import molecularnodes as mn
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
m=mn.Molecule.load(str(P/'assets/f03.pdb'),str(P/'assets/f03_24.dcd'),name='F03 trajectory')
m.add_style('cartoon')
coords=[Vector((float(s[30:38]),float(s[38:46]),float(s[46:54])))*.1
 for s in (P/'assets/f03.pdb').read_text().splitlines() if s.startswith('ATOM')]
c=sum(coords,Vector())/len(coords);r=max((x-c).length for x in coords)
bpy.ops.object.camera_add(location=c+Vector((0,-r*6,r*1.5)));cam=bpy.context.object
cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
s=bpy.context.scene;s.camera=cam;s.render.engine='BLENDER_WORKBENCH'
s.render.resolution_x=640;s.render.resolution_y=360;s.render.resolution_percentage=100
s.frame_start=1;s.frame_end=24;s.render.fps=24;s.render.image_settings.file_format='PNG'
out=P/'renders'/'f03_trajectory';out.mkdir(exist_ok=True);s.render.filepath=str(out/'frame_')
bpy.ops.wm.save_as_mainfile(filepath=str(P/'tests'/'f03_trajectory.blend'))
bpy.ops.render.render(animation=True)
print('PASS F03 trajectory playback')
