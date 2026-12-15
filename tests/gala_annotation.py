import bpy,json
from pathlib import Path
from mathutils import Vector
from biotite.structure.io.pdb import PDBFile
P=Path(r'D:\projects\molecular-animation\pass1')
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.blender_gala')
from bl_ext.pass1local import molecularnodes as mn, blender_gala as gala
from bl_ext.pass1local.blender_gala.core.entity import AtomStructure
from bl_ext.pass1local.blender_gala.core import mn as mn_bridge
mn_bridge.MODULE_CANDIDATES=(mn.__name__,)+mn_bridge.MODULE_CANDIDATES
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
m=mn.Molecule.load(str(P/'assets'/'1UBQ.pdb'),name='ubiquitin');m.add_style('cartoon')
gala.publication_setup(m,preset='figure')
array=PDBFile.read(str(P/'assets'/'1UBQ.pdb')).get_structure(model=1)
structure=AtomStructure(array=array,object=m.object)
labels=gala.label(structure,text='Ubiquitin | 1UBQ',level='selection',
                  size=2,avoid_occlusion=False,billboard=False)
assert len(labels)==1
label=labels[0];s=bpy.context.scene;cam=s.camera
if cam.data.type=='ORTHO': cam.data.ortho_scale*=1.3
else: cam.data.lens*=0.75
from bpy_extras.object_utils import world_to_camera_view
s.render.engine='BLENDER_EEVEE';s.render.resolution_x=960;s.render.resolution_y=540
s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
bpy.context.view_layer.update()
distance=(cam.matrix_world.translation-m.object.matrix_world.translation).length * .7
matrix=cam.matrix_world.normalized()
corners=cam.data.view_frame(scene=s)
scale=1 if cam.data.type=='ORTHO' else distance/abs(corners[0].z)
xmin=min(v.x for v in corners)*scale; xmax=max(v.x for v in corners)*scale
ymin=min(v.y for v in corners)*scale; ymax=max(v.y for v in corners)*scale
label.location=matrix @ Vector((xmin+.06*(xmax-xmin),ymin+.87*(ymax-ymin),-distance))
label.rotation_euler=matrix.to_quaternion().to_euler()
label.data.align_x='LEFT'
label.data.size=(xmax-xmin)*.035
bpy.context.view_layer.update()
projected=world_to_camera_view(s,cam,label.matrix_world.translation)
print('Gala label projection',list(projected), 'camera scale',list(cam.scale))
assert .01<projected.x<.2 and .7<projected.y<.95 and projected.z>0
s.render.filepath=str(P/'renders'/'gala_annotated.png')
bpy.ops.wm.save_as_mainfile(filepath=str(P/'tests'/'gala_annotated.blend'))
bpy.ops.render.render(write_still=True)
print('SUCCESS rendered Gala label',label.name)
