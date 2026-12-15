"""Cutaway and context views of the original Gala schematic membrane."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
src,outdir=sys.argv[sys.argv.index('--')+1:]
out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
s=bpy.context.scene
mem=bpy.data.objects['Membrane'];protein=bpy.data.objects['1C3W']
# Reduce foreground contrast while keeping the protein distinct.
for name,col in [('Lipid Head',(.32,.43,.48,1)),('Lipid Tail',(.20,.29,.34,1))]:
 m=bpy.data.materials.get(name)
 if m:
  m.diffuse_color=col
  if m.use_nodes:
   bs=m.node_tree.nodes.get('Principled BSDF')
   if bs:bs.inputs['Base Color'].default_value=col
# Filter the point fields before instancing so entire lipids are removed.
original=mem.modifiers[0].node_group
tree=original.copy();mem.modifiers[0].node_group=tree
pos=tree.nodes.new('GeometryNodeInputPosition');sep=tree.nodes.new('ShaderNodeSeparateXYZ')
tree.links.new(pos.outputs[0],sep.inputs[0])
def compare(op,source,value):
 node=tree.nodes.new('ShaderNodeMath');node.operation=op
 tree.links.new(source,node.inputs[0]);node.inputs[1].default_value=value
 return node.outputs[0]
def both(a,b):
 node=tree.nodes.new('FunctionNodeBooleanMath');node.operation='AND'
 tree.links.new(a,node.inputs[0]);tree.links.new(b,node.inputs[1]);return node.outputs[0]
window=both(compare('LESS_THAN',sep.outputs['Y'],1.0),
         both(compare('GREATER_THAN',sep.outputs['X'],-7.5),compare('LESS_THAN',sep.outputs['X'],4)))
neg=tree.nodes.new('FunctionNodeBooleanMath');neg.operation='NOT';tree.links.new(window,neg.inputs[0])
sockets=[]
for node in tree.nodes:
 if node.bl_idname=='GeometryNodeInstanceOnPoints':
  sel=node.inputs['Selection'];old=sel.links[0].from_socket
  filtered=both(old,neg.outputs[0]);sockets.append((sel,old,filtered))
assert len(sockets)==2
target=Vector((-2.2,-2.5,0))
bpy.ops.object.camera_add(location=target+Vector((8,-24,8)))
cam=bpy.context.object;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=17;s.camera=cam
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=32
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.view_settings.view_transform='AgX'
for cut in (False,True):
 for socket,old,filtered in sockets:
  tree.links.new(filtered if cut else old,socket)
 bpy.context.view_layer.update()
 dg=bpy.context.evaluated_depsgraph_get()
 count=sum(1 for i in dg.object_instances if i.is_instance and i.parent and i.parent.original==mem)
 name='cutaway' if cut else 'context'
 s.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
 print(name,'membrane instances',count,flush=True)
(out/'notes.json').write_text(json.dumps({'source':'Gala 1C3W schematic membrane scene',
 'cutaway':'Window deletes foreground instances by origin, X -7.5 to 4, Y < 1.0 in scene units',
 'limits':'Protein orientation is inferred. Lipids are schematic. Window is for visibility.'},indent=2))
