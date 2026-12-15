import bpy, math, time, json, statistics, os
from pathlib import Path
from mathutils import Vector
base=Path(r'D:\projects\molecular-animation\pass1')
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24)
obj=bpy.context.object
mat=bpy.data.materials.new('benchmark');mat.diffuse_color=(0.12,0.5,0.75,1);obj.data.materials.append(mat)
bpy.ops.object.camera_add(location=(4,-6,3));camera=bpy.context.object;camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='AREA',location=(1,-4,5));bpy.context.object.data.energy=900
scene=bpy.context.scene;scene.camera=camera;scene.render.resolution_x=640;scene.render.resolution_y=360;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.fps=24
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
devices=[]
for d in prefs.devices:
 d.use=d.type=='OPTIX';devices.append({'name':d.name,'type':d.type,'enabled':d.use})
scene.cycles.device='GPU';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.eevee.taa_render_samples=16
results={}
for engine in ['BLENDER_WORKBENCH','CYCLES','BLENDER_EEVEE']:
 try:
  scene.render.engine=engine
  folder=base/'renders'/'benchmarks'/engine;folder.mkdir(parents=True,exist_ok=True)
  times=[]
  for frame in range(1,7):
   obj.rotation_euler.z=frame*0.2
   scene.frame_set(frame)
   scene.render.filepath=str(folder/f'{frame:04d}.png')
   t=time.perf_counter();bpy.ops.render.render(write_still=True);times.append(time.perf_counter()-t)
  results[engine]={'times_s':times,'first_frame_s':times[0],'median_warm_s':statistics.median(times[1:]),'resolution':[640,360],'frames':6,'cycles_samples':16 if engine=='CYCLES' else None}
 except Exception as e: results[engine]={'error':repr(e)}
(base/'benchmarks'/'renderer-results.json').write_text(json.dumps({'devices':devices,'results':results},indent=2))
print(json.dumps({'devices':devices,'results':results}))

