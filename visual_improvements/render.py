"""Independent Pass 1 display tests. Run using Blender background Python."""
import bpy, json, math, sys, time
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix

args=sys.argv[sys.argv.index('--')+1:]
datafile,outdir,kind=args[:3]
out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
data=json.loads(Path(datafile).read_text(encoding='utf-8'))
assert kind in ('constrained','linear','f03','fold','rig','prody','openmm')
if kind in ('constrained','linear'):
    xyz=np.asarray(data[kind]);groups=np.array(data['groups'])
    fit=np.concatenate([np.asarray(data['constrained']),np.asarray(data['linear'])])
elif kind in ('prody','openmm'):
    xyz=np.asarray(data[kind]['xyz']);groups=np.array(data[kind]['groups']);fit=xyz
elif kind=='rig':
    xyz=np.asarray(data['rig']['xyz']);groups=np.array(data['rig']['groups']);fit=xyz
elif kind=='f03':
    xyz=np.asarray(data['f03']['xyz']);groups=np.array(data['f03']['groups']);fit=xyz
else:
    xyz=np.asarray(data['fold']['xyz']);groups=np.arange(xyz.shape[1])//3
    groups=np.zeros(xyz.shape[1],dtype=int);fit=xyz
assert xyz.shape[0] in (24,47) and np.isfinite(xyz).all()
count=len(xyz);stride=46//(count-1)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
palette=[(.19,.35,.55,1),(.06,.77,.71,1),(.99,.62,.18,1),(.94,.31,.52,1)]
mats=[]
for name,col in zip(('Core','NMP','LID','Linker / boundary'),palette):
    mat=bpy.data.materials.new(name);mat.diffuse_color=col;mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=col
    bs.inputs['Roughness'].default_value=.29
    mats.append(mat)

# Smooth display trace. This is a C-alpha spline, not a secondary-structure assignment.
def trace(q):
    pts=[Vector(v*.1) for v in q]
    dense=[];tag=[]
    for i in range(len(pts)-1):
        p0=pts[max(0,i-1)];p1=pts[i];p2=pts[i+1];p3=pts[min(len(pts)-1,i+2)]
        for j in range(4):
            t=j/4;t2=t*t;t3=t2*t
            dense.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+
                             (-p0+3*p1-3*p2+p3)*t3))
            tag.append(int(groups[i]))
    dense.append(pts[-1]);tag.append(int(groups[-1]))
    verts=[];prev=None;ring=8
    for i,p in enumerate(dense):
        tangent=(dense[min(i+1,len(dense)-1)]-dense[max(i-1,0)]).normalized()
        if prev is None:
            v=Vector((0,0,1))
            if abs(v.dot(tangent))>.9:v=Vector((0,1,0))
        else:v=prev
        v=(v-tangent*v.dot(tangent)).normalized()
        if v.length<.5:raise ValueError('Degenerate trace frame')
        w=tangent.cross(v).normalized();prev=v
        for j in range(ring):
            theta=2*math.pi*j/ring
            width,thick=(.035,.035) if kind=='fold' else (.105,.045)
            verts.append(tuple(p+v*(width*math.cos(theta))+w*(thick*math.sin(theta))))
    return verts,tag
v,tags=trace(xyz[0]);ring=8
faces=[(i*ring+j,i*ring+(j+1)%ring,(i+1)*ring+(j+1)%ring,(i+1)*ring+j)
       for i in range(len(tags)-1) for j in range(ring)]
mesh=bpy.data.meshes.new('C-alpha display trace');mesh.from_pydata(v,[],faces);mesh.update()
obj=bpy.data.objects.new('Trace | source-sampled shape keys',mesh);scene.collection.objects.link(obj)
for mat in mats:mesh.materials.append(mat)
for poly in mesh.polygons:
    poly.material_index=tags[poly.index//ring];poly.use_smooth=True
obj.shape_key_add(name='Basis')
for k in range(1,count):
    key=obj.shape_key_add(name=f'Source {k:02d}')
    verts,_=trace(xyz[k])
    key.data.foreach_set('co',np.asarray(verts,dtype=np.float32).ravel())
    key.value=0;key.keyframe_insert(data_path='value',frame=1+stride*(k-1))
    key.value=1;key.keyframe_insert(data_path='value',frame=1+stride*k)
    if k<count-1:
        key.value=0;key.keyframe_insert(data_path='value',frame=1+stride*(k+1))
action=mesh.shape_keys.animation_data.action
# Set linear interpolation through the current action's layered F-curves.
try:
    slot=mesh.shape_keys.animation_data.action_slot
    curves=action.layers[0].strips[0].channelbag(slot).fcurves
except (AttributeError,IndexError):
    curves=action.fcurves
for fc in curves:
    for key in fc.keyframe_points:key.interpolation='LINEAR'

if kind=='fold':
    # C-alpha sites remain visible and carry a consistent sequence gradient.
    for i in range(xyz.shape[1]):
        t=i/max(1,xyz.shape[1]-1)
        mat=bpy.data.materials.new(f'CA sequence {i+1}')
        col=(.08+.78*t,.72-.33*t,.91-.68*t,1)
        mat.diffuse_color=col;mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=col
        bs.inputs['Roughness'].default_value=.28
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=.13)
        bead=bpy.context.object;bead.name=f'CA {i+1:02d}';bead.data.materials.append(mat)
        for poly in bead.data.polygons:poly.use_smooth=True
        for k,q in enumerate(xyz):
            bead.location=Vector(q[i]*.1)
            bead.keyframe_insert(data_path='location',frame=1+stride*k)
        act=bead.animation_data.action
        try: fcs=act.layers[0].strips[0].channelbag(bead.animation_data.action_slot).fcurves
        except (AttributeError,IndexError):fcs=act.fcurves
        for fc in fcs:
            for key in fc.keyframe_points:key.interpolation='LINEAR'

bpy.context.preferences.filepaths.save_version=0

if kind=='rig':
    for i,point in enumerate(data['rig']['pivots']):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.07,location=Vector(point)*.1)
        marker=bpy.context.object;marker.name=f'Controller pivot {i+1}'
        marker.data.materials.append(mats[3])

flat=fit.reshape(-1,3)*.1
center=(flat.min(0)+flat.max(0))/2
_,_,vh=np.linalg.svd(flat-flat.mean(0),full_matrices=False)
right=Vector(vh[0]);up=Vector(vh[1]);normal=right.cross(up).normalized()
rot=Matrix((right,up,normal)).transposed().to_quaternion()
view=rot.inverted()
projected=[view@Vector(q-center) for q in flat]
xmin=min(v.x for v in projected);xmax=max(v.x for v in projected)
ymin=min(v.y for v in projected);ymax=max(v.y for v in projected)
c=Vector(center)+rot@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0))
bpy.ops.object.camera_add(location=c+normal*60)
cam=bpy.context.object;cam.rotation_mode='QUATERNION';cam.rotation_quaternion=rot
cam.data.type='ORTHO';cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*16/9)*1.25
cam.data.clip_end=250;scene.camera=cam
if kind=='rig':
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    pivots=[world_to_camera_view(scene,cam,Vector(p)*.1) for p in data['rig']['pivots']]
    (out/'pivot-projection.json').write_text(json.dumps([[p.x,p.y] for p in pivots]),encoding='utf-8')
for pos,power,size,col in [
    (normal*18+up*10-right*8,1800,12,(.72,.87,1)),
    (normal*12-up*5+right*12,1400,10,(1,.72,.44)),
    (-normal*8+up*6,1100,8,(.4,.8,1))]:
    bpy.ops.object.light_add(type='AREA',location=c+pos)
    light=bpy.context.object;light.data.energy=power;light.data.shape='DISK'
    light.data.size=size;light.data.color=col
    light.rotation_euler=(c-light.location).to_track_quat('-Z','Y').to_euler()
world=scene.world or bpy.data.worlds.new('World');scene.world=world
world.use_nodes=True;world.node_tree.nodes.get('Background').inputs[0].default_value=(.025,.045,.075,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.45
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x=960;scene.render.resolution_y=540;scene.render.resolution_percentage=100
scene.eevee.taa_render_samples=16
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG';scene.render.fps=24
scene.frame_start=1;scene.frame_end=47
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/(kind+'.blend')))
if '--scene-only' in args:
    print('SCENE_SAVED', kind, flush=True)
    raise SystemExit(0)
times=[]
for f in range(1,48):
    scene.frame_set(f);scene.render.filepath=str(out/f'frame_{f:04d}.png')
    start=time.perf_counter();bpy.ops.render.render(write_still=True)
    times.append(time.perf_counter()-start)
(out/'render.json').write_text(json.dumps({'kind':kind,'frames':47,'fps':24,
    'source_samples':{'constrained':24,'linear':2,'f03':24,'fold':24,'rig':47,'prody':1,'openmm':10}[kind],'display_samples':count,'display_interpolation':'linear between display C-alpha spline meshes',
    'engine':scene.render.engine,'resolution':[960,540],'samples':16,
    'times_s':times,'camera':'fixed PCA projection across full motion envelope'},indent=2))
