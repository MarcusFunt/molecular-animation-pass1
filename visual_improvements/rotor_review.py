"""Re-light the original schematic rotor and add an axis and phase ticks."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
src,outdir=sys.argv[sys.argv.index('--')+1:]
out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
s=bpy.context.scene
for name in ['Hub','Rotor arm','Rotor contact','Stationary contact']:
 o=bpy.data.objects[name]
 mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.diffuse_color=o.color
 bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=o.color
 bs.inputs['Roughness'].default_value=.28;o.data.materials.clear();o.data.materials.append(mat)
def material(name,col):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=col
 m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=col
 return m
guide=material('Axis guide',(.19,.35,.55,1))
bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.035,depth=1.5,location=(0,0,0))
bpy.context.object.name='Fixed axis guide';bpy.context.object.data.materials.append(guide)
for i in range(12):
 t=2*math.pi*i/12
 bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=.055,
     location=(1.95*math.cos(t),1.95*math.sin(t),-.12))
 bpy.context.object.name=f'Phase tick {i*30}';bpy.context.object.data.materials.append(guide)
for ob in s.objects:
 if ob.type=='MESH':
  for face in ob.data.polygons:face.use_smooth=True
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=16
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.view_settings.view_transform='AgX'
world=s.world or bpy.data.worlds.new('World');s.world=world;world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.025,.045,.075,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.45
for loc,power,col in [((1,-3,6),900,(.7,.85,1)),((-4,1,3),700,(1,.72,.44))]:
 bpy.ops.object.light_add(type='AREA',location=loc)
 o=bpy.context.object;o.data.energy=power;o.data.size=4;o.data.color=col
 o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
s.frame_set(1);s.render.filepath='//frames/frame_';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'rotor.blend'))
dist=[]
for f in range(1,97):
 s.frame_set(f)
 dist.append((bpy.data.objects['Rotor contact'].matrix_world.translation-
              bpy.data.objects['Stationary contact'].matrix_world.translation).length)
 s.render.filepath=str(out/f'frame_{f:04d}.png');bpy.ops.render.render(write_still=True)
(out/'rig.json').write_text(json.dumps({'distances':dist,'period_frames':48,'contact_distance':.48,
 'classification':'Schematic rotor. Tangency at one phase; no force or chemistry modeled.'},indent=2))
