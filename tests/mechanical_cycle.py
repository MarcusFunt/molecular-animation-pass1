"""Illustrative rotor with a periodic contact, independent of biological mechanisms."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector
P=Path(r'D:\projects\molecular-animation\pass1')
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def sphere(name,loc,r,color):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=r,location=loc)
 o=bpy.context.object;o.name=name;o.color=(*color,1);return o
def rod(name,a,b,r,color):
 a,b=Vector(a),Vector(b)
 bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=(b-a).length,location=(a+b)/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
 o.color=(*color,1);return o
sphere('Hub',(0,0,0),.35,(.2,.5,.75))
bpy.ops.object.empty_add(location=(0,0,0));rot=bpy.context.object;rot.name='Rotor controller'
arm=rod('Rotor arm',(0,0,0),(1.5,0,0),.12,(.15,.65,.85))
tip=sphere('Rotor contact',(1.5,0,0),.24,(.1,.8,.65))
for o in (arm,tip):o.parent=rot
fixed=sphere('Stationary contact',(1.5,0,.48),.24,(.95,.55,.18))
for f in range(1,98):
 rot.rotation_euler.z=2*math.pi*(f-1)/48
 rot.keyframe_insert(data_path='rotation_euler',frame=f)
sc=bpy.context.scene
bpy.ops.object.camera_add(location=(0,-6,5));cam=bpy.context.object
cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=5.5
sc.camera=cam;sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_x=640;sc.render.resolution_y=360
sc.render.resolution_percentage=100;sc.frame_start=1;sc.frame_end=96;sc.render.fps=24
sc.display.shading.color_type='OBJECT';sc.display.shading.light='STUDIO'
sc.render.image_settings.file_format='PNG'
poses=[];dist=[]
for f in range(1,98):
 sc.frame_set(f);poses.append(rot.matrix_world.copy())
 dist.append((tip.matrix_world.translation-fixed.matrix_world.translation).length)
err=max(abs(poses[0][i][j]-poses[k][i][j]) for k in (48,96) for i in range(4) for j in range(4))
assert err<1e-4 and abs(dist[0]-.48)<1e-4
assert max(abs(dist[f+48]-dist[f]) for f in range(49))<1e-4
out=P/'renders'/'mechanical_cycle';out.mkdir(exist_ok=True)
sc.frame_set(1);sc.render.filepath=str(out/'frame_')
bpy.ops.wm.save_as_mainfile(filepath=str(P/'tests'/'mechanical_cycle.blend'))
bpy.ops.render.render(animation=True)
(P/'reports'/'mechanical-cycle-metrics.json').write_text(json.dumps({
 'classification':'illustrative rotary contact, not a biological motor',
 'period_frames':48,'rendered_frames':96,'fps':24,'endpoint_matrix_error':err,
 'contact_distance_at_boundary':dist[0],'sum_contact_radii':.48,
 'phases':{'1':'contact','13':'departure','25':'opposite','37':'approach','49':'contact'},
 'distances':dist},indent=2))
print('PASS periodic rotor contact',err,dist[0])
