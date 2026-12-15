from pathlib import Path
import bpy, math, os
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_cube_add()
obj=bpy.context.object
for f in (1,24):
 obj.rotation_euler.z=(f-1)*2*math.pi/24
 obj.keyframe_insert(data_path='rotation_euler',frame=f)
bpy.ops.object.camera_add(location=(5,-5,4), rotation=(math.radians(65),0,math.radians(45)))
scene=bpy.context.scene
scene.camera=bpy.context.object
scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=640;scene.render.resolution_y=360;scene.render.resolution_percentage=100
scene.frame_start=1;scene.frame_end=24;scene.render.fps=24
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(Path(__file__).resolve().parents[1] / 'renders/workbench/frame_')
os.makedirs(os.path.dirname(scene.render.filepath),exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().parents[1] / 'tests/workbench_rotation.blend'))
bpy.ops.render.render(animation=True)
