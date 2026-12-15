import bpy, math, sys
from pathlib import Path
from mathutils import Vector
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
from bl_ext.pass1local import molecularnodes as mn
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
m=mn.Molecule.load(str(Path(__file__).resolve().parents[1] / 'assets/1UBQ.cif'),name='ubiquitin')
m.add_style('cartoon')
print('MN OBJECT:',m.object.name)
scene=bpy.context.scene
bpy.ops.object.camera_add(location=(12,-12,10))
cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=640;scene.render.resolution_y=360
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(Path(__file__).resolve().parents[1] / 'renders/molecularnodes-ubiquitin-cif.png')
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().parents[1] / 'tests/molecularnodes_ubiquitin_cif.blend'))
bpy.ops.render.render(write_still=True)

