"""Render independent Amadeus module outputs with its Blender mesh helpers."""
from pathlib import Path
import sys
import bpy,numpy as np
from mathutils import Vector
P=Path(r'D:\projects\molecular-animation\pass1')
sys.path.insert(0,str(P/'repositories/Molecular_Animation'))
from molanim.blender.mesh import points_mesh,absolute_keys
for label in ['hinge','morph','f03','cycle']:
    xyz=np.load(P/('assets/amadeus_'+label+'.npz'))['xyz']*.1
    n=len(xyz)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    col=bpy.context.scene.collection
    obj=points_mesh('Amadeus_'+label,xyz[0],collection=col)
    key=absolute_keys(obj,xyz)
    for i in range(n):
        key.eval_time=10*i
        key.keyframe_insert(data_path='eval_time',frame=i+1)
    group=bpy.data.node_groups.new('CA beads','GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    nodes=group.nodes;links=group.links
    src=nodes.new('NodeGroupInput');out=nodes.new('NodeGroupOutput')
    sphere=nodes.new('GeometryNodeMeshIcoSphere');sphere.inputs['Radius'].default_value=.10
    sphere.inputs['Subdivisions'].default_value=2
    inst=nodes.new('GeometryNodeInstanceOnPoints')
    links.new(src.outputs['Geometry'],inst.inputs['Points'])
    links.new(sphere.outputs['Mesh'],inst.inputs['Instance'])
    links.new(inst.outputs['Instances'],out.inputs['Geometry'])
    mod=obj.modifiers.new('CA display','NODES');mod.node_group=group
    center=Vector(xyz[0].mean(0));radius=max((Vector(v)-center).length for v in xyz.reshape(-1,3))
    bpy.ops.object.camera_add(location=center+Vector((0,-radius*4.5,radius*1.3)))
    cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH'
    scene.render.resolution_x=640;scene.render.resolution_y=360;scene.render.resolution_percentage=100
    scene.render.fps=24;scene.frame_start=1;scene.frame_end=n;scene.frame_set(1)
    folder=P/'renders'/('amadeus_'+label);folder.mkdir(exist_ok=True)
    scene.render.filepath=str(folder/'frame_')
    bpy.ops.wm.save_as_mainfile(filepath=str(P/'tests'/('amadeus_'+label+'.blend')))
    bpy.ops.render.render(animation=True)
    print('Rendered',label,n,flush=True)
