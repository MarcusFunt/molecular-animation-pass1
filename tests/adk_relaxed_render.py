import bpy,math
from mathutils import Vector
from pathlib import Path
src=Path(str(Path(__file__).resolve().parents[1] / 'assets/adk_relaxed_ca.pdb'))
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
from bl_ext.pass1local import molecularnodes as mn
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
m=mn.Molecule.load(str(src),name='AdK_constrained_interpolation')
m.add_style('spheres')
coords=[]
for line in src.read_text().splitlines():
 if line.startswith('ENDMDL'): break
 if line.startswith('ATOM'): coords.append(Vector((float(line[30:38]),float(line[38:46]),float(line[46:54])))*0.1)
center=sum(coords,Vector())/len(coords)
radius=max((v-center).length for v in coords)
bpy.ops.object.camera_add(location=center+Vector((0,-radius*5.5,radius*1.2)))
camera=bpy.context.object;camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene;scene.camera=camera;scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=640;scene.render.resolution_y=360;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.frame_start=1;scene.frame_end=24;scene.render.fps=24
scene.render.filepath=str(Path(__file__).resolve().parents[1] / 'renders/adk_relaxed/frame_')
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().parents[1] / 'tests/adk_relaxed_mn.blend'))
bpy.ops.render.render(animation=True)

