"""Matched scene, frame, camera and resolution benchmark for three Blender engines."""
import bpy,sys,json,time,statistics,subprocess,threading,ctypes
from pathlib import Path
blend,outdir=sys.argv[sys.argv.index('--')+1:]
out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blend)
s=bpy.context.scene
stop=threading.Event();vram=[]
def poll():
    while not stop.is_set():
        try:
            r=subprocess.run(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],
                capture_output=True,text=True,timeout=3,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            vram.append(int(r.stdout.splitlines()[0]))
        except Exception:pass
        stop.wait(.5)
th=threading.Thread(target=poll,daemon=True);th.start()
results={}
for engine in ('BLENDER_WORKBENCH','BLENDER_EEVEE','CYCLES'):
    s.render.engine=engine
    s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.view_settings.view_transform='AgX'
    if engine=='BLENDER_WORKBENCH':
        s.display.shading.color_type='MATERIAL';s.display.shading.light='STUDIO'
        s.display.shading.show_cavity=True
    if engine=='BLENDER_EEVEE':s.eevee.taa_render_samples=16
    if engine=='CYCLES':
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        if not any(d.use for d in prefs.devices):raise RuntimeError('No OptiX device')
        s.cycles.device='GPU';s.cycles.samples=32;s.cycles.use_denoising=True
        s.cycles.use_adaptive_sampling=True
    folder=out/engine;folder.mkdir(exist_ok=True)
    times=[]
    for f in (1,17,33,47):
        s.frame_set(f);s.render.filepath=str(folder/f'frame_{f:04d}.png')
        t=time.perf_counter();bpy.ops.render.render(write_still=True);times.append(time.perf_counter()-t)
    if engine=='CYCLES':
        s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_depth='16'
        s.frame_set(17);s.render.filepath=str(folder/'frame_0017.exr');bpy.ops.render.render(write_still=True)
    results[engine]={'frames':[1,17,33,47],'seconds':times,'first_s':times[0],
       'warm_median_s':statistics.median(times[1:]),'samples':32 if engine=='CYCLES' else 16 if engine=='BLENDER_EEVEE' else None}
stop.set();th.join(timeout=4)
report={'scene':'same constrained AdK trace and fixed camera','resolution':[960,540],
    'engines':results,'peak_system_gpu_mib_observed':max(vram) if vram else None,
    'telemetry':'nvidia-smi system-wide sampled every 0.5 s; not process-specific',
    'caveat':'Workbench uses studio shading. EEVEE and Cycles use scene materials and lights. Sampling and lighting models differ.'}
(out/'benchmark.json').write_text(json.dumps(report,indent=2))
print('PASS matched renderer benchmark')
