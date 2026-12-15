import bpy,math
from mathutils import Vector
from pathlib import Path
p=Path(r'D:\projects\molecular-animation\pass1')
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.proteinblender')
bpy.ops.wm.open_mainfile(filepath=str(p/'tests'/'proteinblender_morphset.blend'))
cube=bpy.data.objects.get('Cube')
if cube: bpy.data.objects.remove(cube,do_unlink=True)
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
pts=[]
for obj in scene.objects:
 if obj.type=='MESH' and not obj.hide_render:
  for corner in obj.bound_box: pts.append(obj.matrix_world @ Vector(corner))
assert pts,'no mesh bounds'
lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)));hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)))
center=(lo+hi)/2;radius=max((hi-lo).length/2,0.1)
bpy.ops.object.camera_add(location=center+Vector((0,-radius*6,radius*1.6)))
cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=110;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.render.resolution_x=640;scene.render.resolution_y=360;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.frame_start=1;scene.frame_end=24;scene.render.fps=24
out=p/'renders'/'proteinblender_morphset';out.mkdir(exist_ok=True);scene.render.filepath=str(out/'frame_')
bpy.ops.wm.save_as_mainfile(filepath=str(p/'tests'/'proteinblender_morphset_render.blend'))
bpy.ops.render.render(animation=True)



