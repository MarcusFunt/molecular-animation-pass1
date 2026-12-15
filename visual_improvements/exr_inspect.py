"""Inspect the original linear EXR masters and export AgX review frames."""
import bpy,sys,json
from pathlib import Path
import numpy as np
src,outdir=sys.argv[sys.argv.index('--')+1:]
out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
files=sorted(Path(src).glob('*.exr'));assert len(files)==24
s=bpy.context.scene;s.view_settings.view_transform='AgX'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
rows=[]
for i,p in enumerate(files):
 im=bpy.data.images.load(str(p),check_existing=False)
 w,h=im.size
 buf=np.empty(w*h*4,dtype=np.float32);im.pixels.foreach_get(buf)
 px=buf.reshape(h,w,4)[:,:,:3]
 assert np.isfinite(px).all() and (w,h)==(1920,1080)
 lum=px@np.array([.2126,.7152,.0722],dtype=np.float32)
 rows.append({'frame':i+1,'size':[w,h],'min_rgb':float(px.min()),'max_rgb':float(px.max()),
  'luminance_percentiles':np.percentile(lum,[0,50,90,99,100]).tolist()})
 if i in (0,11,23):
  im.save_render(str(out/f'frame_{i+1:04d}.png'),scene=s)
 bpy.data.images.remove(im)
(out/'exr-inspection.json').write_text(json.dumps({'frames':rows,
 'note':'Finite-value and luminance checks. Camera motion prevents interpreting frame differences as noise.'},indent=2))
print('PASS inspected',len(rows),'linear EXRs')
