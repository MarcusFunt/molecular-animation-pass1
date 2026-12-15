"""Comparable independent molecular scene benchmark. Production saves half-float EXR."""
import bpy,time,json,statistics,subprocess,threading,os,ctypes,math
from pathlib import Path
from mathutils import Vector
start=time.perf_counter()
P=Path(r'D:\projects\molecular-animation\pass1')
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.molecularnodes')
from bl_ext.pass1local import molecularnodes as mn
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
m=mn.Molecule.load(str(P/'assets'/'1UBQ.pdb'),name='ubiquitin');m.add_style('cartoon')
coords=[Vector((float(s[30:38]),float(s[38:46]),float(s[46:54])))*.1
 for s in (P/'assets'/'1UBQ.pdb').read_text().splitlines() if s.startswith('ATOM')]
c=sum(coords,Vector())/len(coords);radius=max((x-c).length for x in coords)
bpy.ops.object.camera_add();cam=bpy.context.object
bpy.ops.object.light_add(type='AREA',location=c+Vector((0,-radius*2,radius*4)));bpy.context.object.data.energy=1000
sc=bpy.context.scene;sc.camera=cam;sc.render.resolution_percentage=100;sc.render.fps=24
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
assert any(d.type=='OPTIX' and d.use for d in prefs.devices), 'OptiX device unavailable'
sc.cycles.device='GPU';sc.cycles.samples=128;sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=True;sc.eevee.taa_render_samples=32
build=time.perf_counter()-start
class PMC(ctypes.Structure):
 _fields_=[('cb',ctypes.c_ulong),('PageFaultCount',ctypes.c_ulong)]+[(n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
def memory():
 try:
  m=PMC();m.cb=ctypes.sizeof(m)
  ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
  fn=ctypes.windll.psapi.GetProcessMemoryInfo
  fn.argtypes=[ctypes.c_void_p,ctypes.POINTER(PMC),ctypes.c_ulong]
  fn.restype=ctypes.c_int
  if not fn(ctypes.windll.kernel32.GetCurrentProcess(),ctypes.byref(m),m.cb):return None
  return int(m.PeakWorkingSetSize/1024**2)
 except Exception:return None
stop=threading.Event();vram=[];ram=[]
def poll():
 while not stop.wait(.5):
  val=memory()
  if val:ram.append(val)
  try:
   r=subprocess.run(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=3,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
   vram.append(int(r.stdout.splitlines()[0]))
  except Exception:pass
th=threading.Thread(target=poll,daemon=True);th.start()
stats={}
for engine,res,n in [('CYCLES',(1920,1080),24)]:
 try:
  sc.render.engine=engine;sc.render.resolution_x,sc.render.resolution_y=res
  sc.render.image_settings.file_format='OPEN_EXR' if engine=='CYCLES' else 'PNG'
  sc.render.image_settings.color_mode='RGB'
  sc.render.image_settings.color_depth='16' if engine=='CYCLES' else '8'
  folder=P/'renders'/'molecular_production_segment'/engine;folder.mkdir(parents=True,exist_ok=True)
  times=[]
  for f in range(1,n+1):
   angle=(f-1)*.025
   cam.location=c+Vector((math.sin(angle)*radius*6,-math.cos(angle)*radius*6,radius*1.5))
   cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
   sc.render.filepath=str(folder/(f'frame_{f:04d}.'+('exr' if engine=='CYCLES' else 'png')))
   t=time.perf_counter();bpy.ops.render.render(write_still=True);times.append(time.perf_counter()-t)
  stats[engine]={'resolution':res,'frames':n,'times_s':times,'first_frame_s':times[0],
   'warm_median_s':statistics.median(times[1:]),'total_render_s':sum(times)}
 except Exception as exc:stats[engine]={'error':repr(exc)}
stop.set();th.join(timeout=4)
report={'scene':'1UBQ cartoon, camera orbit','build_s':build,'fps':24,'cycles_samples':128,
 'eevee_samples':32,'cycles_adaptive':True,'cycles_denoising':True,
 'view_transform':sc.view_settings.view_transform,'production_format':'RGB half-float EXR',
 'devices':[{'name':d.name,'type':d.type,'enabled':d.use} for d in prefs.devices],
 'peak_gpu_used_mib_observed':max(vram) if vram else None,
 'gpu_sampling':'system-wide nvidia-smi every 0.5s',
 'peak_blender_working_set_mib':max(ram) if ram else memory(),'engines':stats}
(P/'benchmarks'/'molecular-production-segment.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
if any('error' in s for s in stats.values()):raise RuntimeError('A renderer failed')
