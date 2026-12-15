import bpy,math,json
from mathutils import Vector
from pathlib import Path
p=Path(r'D:\projects\molecular-animation\pass1')
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
from bl_ext.pass1local import molecularnodes as mn
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
m=mn.Molecule.load(str(p/'assets/1ubq_openmm_topology.pdb'),str(p/'assets/1ubq_openmm_short.dcd'),name='OpenMM_ubiquitin')
m.add_style('spheres')
coords=[]
for line in (p/'assets/1ubq_openmm_topology.pdb').read_text().splitlines():
 if line.startswith('ATOM'): coords.append(Vector((float(line[30:38]),float(line[38:46]),float(line[46:54])))*0.1)
c=sum(coords,Vector())/len(coords);radius=max((v-c).length for v in coords)
bpy.ops.object.camera_add(location=c+Vector((0,-radius*6,radius*1.5)))
cam=bpy.context.object;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.render.resolution_x=640;scene.render.resolution_y=360;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.frame_start=1;scene.frame_end=10;scene.render.fps=24
folder=p/'renders'/'openmm_trajectory';folder.mkdir(exist_ok=True)
scene.render.filepath=str(folder/'frame_')
bpy.ops.wm.save_as_mainfile(filepath=str(p/'tests'/'openmm_trajectory_mn.blend'))
bpy.ops.render.render(animation=True)
