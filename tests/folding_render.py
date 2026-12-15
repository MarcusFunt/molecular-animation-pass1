import bpy,json
from mathutils import Vector
from pathlib import Path
P=Path(r'D:\projects\molecular-animation\pass1')
d=json.loads((P/'reports'/'chignolin-segment.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
colors=[(0.08+0.65*i/9,0.65-0.35*i/9,0.9-0.65*i/9,1) for i in range(10)]
for i in range(10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8)
    ob=bpy.context.object;ob.name=f'CA_{i+1}'
    ob.scale=(.19,.19,.19);ob.color=colors[i]
    for f,s in enumerate(d['samples'],1):
        ob.location=Vector(s['ca_A'][i])*.1
        ob.keyframe_insert(data_path='location',frame=f)
for i in range(9):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=.075,depth=1)
    ob=bpy.context.object;ob.name=f'Link_{i+1}';ob.color=colors[i]
    for f,s in enumerate(d['samples'],1):
        a,b=[Vector(s['ca_A'][j])*.1 for j in (i,i+1)]
        ob.location=(a+b)*.5
        ob.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
        ob.scale=(1,1,(b-a).length)
        for key in ('location','rotation_euler','scale'):ob.keyframe_insert(data_path=key,frame=f)
points=[Vector(x)*.1 for sample in d['samples'] for x in sample['ca_A']]
center=sum(points,Vector())/len(points)
radius=max((x-center).length for x in points)
bpy.ops.object.camera_add(location=center+Vector((0,-3*radius,1.05*radius)));cam=bpy.context.object
cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
view=cam.rotation_euler.to_quaternion().inverted()
projected=[view@(x-center) for x in points]
width=max(x.x for x in projected)-min(x.x for x in projected)
height=max(x.y for x in projected)-min(x.y for x in projected)
shift=Vector(((max(x.x for x in projected)+min(x.x for x in projected))/2,
              (max(x.y for x in projected)+min(x.y for x in projected))/2,0))
cam.location+=view.inverted()@shift
cam.data.ortho_scale=max(width,height*640/360)*1.35
s=bpy.context.scene;s.camera=cam;s.frame_start=1;s.frame_end=24;s.render.fps=24
s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO';s.display.shading.color_type='OBJECT'
s.display.shading.show_cavity=True;s.display.shading.background_type='WORLD'
s.render.resolution_x=640;s.render.resolution_y=360;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
out=P/'renders'/'chignolin_folding';out.mkdir(exist_ok=True)
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(P/'tests'/'chignolin_folding.blend'))
for f in range(1,25):
    s.frame_set(f);s.render.filepath=str(out/f'frame_{f:04d}.png');bpy.ops.render.render(write_still=True)
print('SUCCESS deposited MD CA trace, 24 samples')