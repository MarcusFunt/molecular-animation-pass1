"""Camera orbit of the saved 8H9T assembly selection, colored by chain."""
import bpy,sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
datafile,outdir=args[:2]
scene_only='--scene-only' in args[2:]
out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
data=json.loads(Path(datafile).read_text(encoding='utf-8'))['assembly']
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
palette=[(.06,.77,.71,1),(.99,.62,.18,1),(.19,.35,.55,1),(.94,.31,.52,1),(.45,.63,.94,1)]
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.14)
proto=bpy.context.object
v=np.array([list(x.co) for x in proto.data.vertices])
faces=np.array([list(x.vertices) for x in proto.data.polygons])
bpy.data.objects.remove(proto,do_unlink=True)
chains=sorted(set(x['chain'] for x in data))
for k,chain in enumerate(chains):
 q=np.array([x['xyz'] for x in data if x['chain']==chain])*.1
 verts=(q[:,None,:]+v[None,:,:]).reshape(-1,3)
 fs=(faces[None,:,:]+np.arange(len(q))[:,None,None]*len(v)).reshape(-1,3)
 mesh=bpy.data.meshes.new(chain);mesh.from_pydata(verts.tolist(),[],fs.tolist());mesh.update()
 ob=bpy.data.objects.new('Chain '+chain,mesh);s.collection.objects.link(ob)
 mat=bpy.data.materials.new('Chain '+chain);mat.use_nodes=True;col=palette[k%len(palette)]
 mat.diffuse_color=col;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=col
 mesh.materials.append(mat)
 for f in mesh.polygons:f.use_smooth=True
xyz=np.array([x['xyz'] for x in data])*.1;c=Vector((xyz.min(0)+xyz.max(0))/2)
r=max((Vector(q)-c).length for q in xyz)
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=r*4.2;cam.data.clip_end=500
for pos,power,size,col in [(Vector((1,-2,3))*r,12000,r*2,(.7,.85,1)),
                            (Vector((-2,1,1))*r,9000,r*2,(1,.72,.44))]:
 bpy.ops.object.light_add(type='AREA',location=c+pos)
 o=bpy.context.object;o.data.energy=power;o.data.size=size;o.data.color=col
 o.rotation_euler=(c-o.location).to_track_quat('-Z','Y').to_euler()
world=s.world or bpy.data.worlds.new('World');s.world=world;world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.025,.045,.075,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.45
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=16
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.view_settings.view_transform='AgX';s.frame_start=1;s.frame_end=47
def position(f):
 t=(f-1)/46*math.pi/2
 cam.location=c+Vector((math.sin(t)*r*4,-math.cos(t)*r*4,r*1.1))
 cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
# Persist the complete orbit before saving. Rendering uses the saved animation.
cam.rotation_mode='QUATERNION'
previous=None
for f in range(1,48):
 position(f)
 quat=cam.rotation_euler.to_quaternion()
 if previous is not None and previous.dot(quat)<0:
  quat.negate()
 cam.rotation_quaternion=quat
 cam.keyframe_insert(data_path='location',frame=f)
 cam.keyframe_insert(data_path='rotation_quaternion',frame=f)
 previous=quat.copy()
action=cam.animation_data.action
try:
 curves=action.layers[0].strips[0].channelbag(cam.animation_data.action_slot).fcurves
except (AttributeError,IndexError):
 curves=action.fcurves
for fc in curves:
 for key in fc.keyframe_points:key.interpolation='LINEAR'
(out/'orbit_spec.json').write_text(json.dumps({'center':list(c),'radius':r,'frames':47,'angle_radians':math.pi/2},indent=2),encoding='utf-8')
s.frame_set(1);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'assembly.blend'))
for f in ([] if scene_only else range(1,48)):
 s.frame_set(f);s.render.filepath=str(out/f'frame_{f:04d}.png');bpy.ops.render.render(write_still=True)
print('PASS assembly orbit',len(data),'sites',len(chains),'chains')
