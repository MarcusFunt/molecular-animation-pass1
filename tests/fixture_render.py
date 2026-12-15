"""Standalone CA point representations of the selected F04/F05 fixtures."""
import bpy,json,math,time,statistics
from pathlib import Path
from mathutils import Vector,Matrix
P=Path(r'D:\projects\molecular-animation\pass1')
for tag in ('F04','F05'):
 rows=json.loads((P/'assets'/f'{tag}-ca.json').read_text())
 coords=[Vector(r['xyz'])*.1 for r in rows]
 center=sum(coords,Vector())/len(coords);radius=max((x-center).length for x in coords)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 mesh=bpy.data.meshes.new(tag);mesh.from_pydata(coords,[],[]);mesh.update()
 ob=bpy.data.objects.new(tag,mesh);bpy.context.collection.objects.link(ob)
 mat=bpy.data.materials.new(tag+' color');mat.diffuse_color=(.12,.65,.82,1);ob.data.materials.append(mat)
 group=bpy.data.node_groups.new(tag+' points','GeometryNodeTree')
 group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
 group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 ns=group.nodes;links=group.links
 inp=ns.new('NodeGroupInput');out=ns.new('NodeGroupOutput')
 pts=ns.new('GeometryNodeMeshToPoints');pts.inputs['Radius'].default_value=.12
 ico=ns.new('GeometryNodeMeshIcoSphere');ico.inputs['Radius'].default_value=.12;ico.inputs['Subdivisions'].default_value=1
 sm=ns.new('GeometryNodeSetMaterial');sm.inputs['Material'].default_value=mat
 inst=ns.new('GeometryNodeInstanceOnPoints')
 links.new(inp.outputs['Geometry'],pts.inputs['Mesh']);links.new(ico.outputs['Mesh'],sm.inputs['Geometry'])
 links.new(pts.outputs['Points'],inst.inputs['Points']);links.new(sm.outputs['Geometry'],inst.inputs['Instance'])
 links.new(inst.outputs['Instances'],out.inputs['Geometry'])
 mod=ob.modifiers.new('CA representation','NODES');mod.node_group=group
 if tag=='F04':
  ob.shape_key_add(name='Basis')
  key=ob.shape_key_add(name='Illustrative local rotation')
  selected=[i for i,r in enumerate(rows) if 30<=r['residue']<=59]
  assert selected
  pivot=sum((coords[i] for i in selected),Vector())/len(selected)
  rot=Matrix.Rotation(.25,4,'Z')
  for i in selected:key.data[i].co=pivot+rot@(coords[i]-pivot)
  key.value=0;key.keyframe_insert(data_path='value',frame=1)
  key.value=1;key.keyframe_insert(data_path='value',frame=24)
 bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=radius*2.7
 cam.location=center+Vector((0,-radius*4,radius*1.5));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
 sc=bpy.context.scene;sc.camera=cam;sc.render.engine='BLENDER_WORKBENCH'
 sc.display.shading.color_type='MATERIAL';sc.display.shading.light='STUDIO'
 sc.render.resolution_x=640;sc.render.resolution_y=360;sc.render.resolution_percentage=100
 sc.render.image_settings.file_format='PNG';sc.render.fps=24;sc.frame_start=1;sc.frame_end=24
 folder=P/'renders'/tag;folder.mkdir(exist_ok=True)
 sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(P/'tests'/f'{tag}.blend'))
 times=[]
 for f in range(1,25 if tag=='F04' else 4):
  sc.frame_set(f);sc.render.filepath=str(folder/f'frame_{f:04d}.png')
  t=time.perf_counter();bpy.ops.render.render(write_still=True);times.append(time.perf_counter()-t)
 (P/'reports'/f'{tag}-render.json').write_text(json.dumps({'ca_count':len(rows),'times_s':times,
  'classification':'illustrative local rotation' if tag=='F04' else 'assembly 1 CA rendering scaling'},indent=2))
print('PASS independent fixture renders')
