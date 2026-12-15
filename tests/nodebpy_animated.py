import bpy
from pathlib import Path
from mathutils import Vector
p=Path(r'D:\projects\molecular-animation\pass1')
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
bpy.ops.wm.open_mainfile(filepath=str(p/'tests'/'nodebpy_databpy.blend'))
default_cube=bpy.data.objects.get('Cube')
if default_cube: bpy.data.objects.remove(default_cube,do_unlink=True)
obj=bpy.data.objects['Pass1Data'];attr=obj.data.attributes['ids']
vals=[x.value for x in attr.data];assert vals==[1,2,3], vals
ng=bpy.data.node_groups['Pass1NodeTree'];assert len(ng.nodes)>0 and len(ng.links)>0
mod=obj.modifiers.new('NodeTest','NODES');mod.node_group=ng
cube_node=next(n for n in ng.nodes if n.bl_idname=='GeometryNodeMeshCube')
for frame,size in [(1,.6),(24,1.8)]:
 cube_node.inputs['Size'].default_value=(size,size,size)
 cube_node.inputs['Size'].keyframe_insert(data_path='default_value',frame=frame)
scene_check=bpy.context.scene
scene_check.frame_set(1);a=tuple(cube_node.inputs['Size'].default_value)
scene_check.frame_set(24);b=tuple(cube_node.inputs['Size'].default_value)
assert a!=b,(a,b)
scene=bpy.context.scene
bpy.ops.object.camera_add(location=(4,-6,3));cam=bpy.context.object;cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.render.resolution_x=640;scene.render.resolution_y=360;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.frame_start=1;scene.frame_end=24;scene.render.fps=24
out=p/'renders'/'nodebpy_animation';out.mkdir(exist_ok=True);scene.render.filepath=str(out/'frame_')
bpy.ops.wm.save_as_mainfile(filepath=str(p/'tests'/'nodebpy_animated.blend'))
bpy.ops.render.render(animation=True)
print('PASS: reopened databpy attributes and animated nodebpy geometry')