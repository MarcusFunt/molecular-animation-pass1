from pathlib import Path
import bpy,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
p=str(Path(__file__).resolve().parents[1])
bpy.ops.wm.open_mainfile(filepath=p+r'\tests\gala_annotated.blend')
s=bpy.context.scene
for o in bpy.data.objects:
 if 'Label' in o.name or o.type=='CAMERA':
  print('OBJECT',o.name,o.type,'location',list(o.location),'world',list(o.matrix_world.translation),
        'hide_render',o.hide_render,'hide_viewport',o.hide_viewport,'dimensions',list(o.dimensions),
        'collections',[(c.name,c.hide_render,c.hide_viewport) for c in o.users_collection],
        'projection',list(world_to_camera_view(s,s.camera,o.matrix_world.translation)),
        'data',str(o.data), 'size',getattr(o.data,'size',None))
