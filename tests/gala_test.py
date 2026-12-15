import bpy
from mathutils import Vector
from pathlib import Path
p=Path(r'D:\projects\molecular-animation\pass1')
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.blender_gala')
from bl_ext.pass1local import molecularnodes as mn
from bl_ext.pass1local import blender_gala as gala
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
m=mn.Molecule.load(str(p/'assets'/'1UBQ.pdb'),name='ubiquitin');m.add_style('cartoon')
gala.publication_setup(m,preset='figure')
scene=bpy.context.scene
scene.render.resolution_x=640;scene.render.resolution_y=360;scene.render.resolution_percentage=100
scene.render.engine='BLENDER_EEVEE';scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(p/'renders'/'gala_ubiquitin.png')
bpy.ops.wm.save_as_mainfile(filepath=str(p/'tests'/'gala_ubiquitin.blend'))
bpy.ops.render.render(write_still=True)
print('SUCCESS: Gala publication_setup and render')

