from pathlib import Path
import bpy,numpy as np,json
from mathutils import Vector
P=Path(__file__).resolve().parents[1]
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
bpy.ops.wm.open_mainfile(filepath=str(P/'tests/nodebpy_databpy.blend'))
obj=bpy.data.objects['Pass1Data']
expected=np.array([[.25,.5,.75],[1.25,.5,.75],[.25,1.5,.75]],dtype=float)
actual=np.array([list(v.co) for v in obj.data.vertices])
ids=[a.value for a in obj.data.attributes['ids'].data]
err=float(abs(actual-expected).max())
assert err<1e-6 and ids==[1,2,3],(err,ids)
# Diagnostic geometry makes the three stored positions visible in a headless render.
for old in list(bpy.data.objects):bpy.data.objects.remove(old,do_unlink=True)
for p in actual:bpy.ops.mesh.primitive_uv_sphere_add(radius=.12,location=p)
c=Vector(actual.mean(0));bpy.ops.object.camera_add(location=c+Vector((2,-3,2)))
cam=bpy.context.object;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
s=bpy.context.scene;s.camera=cam;s.render.engine='BLENDER_WORKBENCH'
s.render.resolution_x=640;s.render.resolution_y=360;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.filepath=str(P/'renders/databpy_diagnostic.png')
bpy.ops.render.render(write_still=True)
result={'position_max_error':err,'attribute_ids':ids,'tolerance':1e-6,'reopened':True}
(P/'reports/databpy-reopen.json').write_text(json.dumps(result,indent=2));print(result)
