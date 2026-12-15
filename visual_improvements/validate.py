"""Verify all final encoded review videos and recorded geometry checks."""
import argparse,json,subprocess,shutil
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);a=p.parse_args()
v=a.base/'deliverables'
expected={'adk_constrained':47,'adk_linear':47,'adk_dims':47,'chignolin':47,
 'adk_constrained_side':47,'adk_dims_side':47,'proteinblender_controllers':47,
 'rotor_contact':96,'prody_mode':47,'openmm_amplified':47,'assembly_orbit':47}
ff=shutil.which('ffmpeg');probe=shutil.which('ffprobe')
assert ff and probe
rows={}
for name,count in expected.items():
 f=v/(name+'.mp4');assert f.exists() and f.stat().st_size>10000,f
 info=json.loads(subprocess.check_output([probe,'-v','error','-select_streams','v:0',
  '-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_frames','-of','json',str(f)]))
 s=info['streams'][0]
 assert (s['width'],s['height'],s['avg_frame_rate'],int(s['nb_frames']))==(1280,720,'24/1',count),(name,s)
 raw=subprocess.check_output([ff,'-v','error','-i',str(f),'-vf','scale=128:72',
                              '-f','rawvideo','-pix_fmt','rgb24','-'])
 frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,72,128,3)
 assert len(frames)==count and all(x.std()>2 for x in frames),name
 rows[name]={'frames':count,'resolution':[1280,720],'fps':24,'codec':s['codec_name'],
             'min_frame_std':float(min(x.std() for x in frames)),'bytes':f.stat().st_size}
screen=json.loads((a.base/'data/geometry-screen.json').read_text(encoding='utf-8'))
assert screen['metrics']['constrained']['flagged_backbone_bond_frames']==0
assert screen['metrics']['constrained']['max_nonlocal_heavy_pairs_under_2A']==0
refine=json.loads((a.base/'data/refinement.json').read_text(encoding='utf-8'))
assert all(x['after']==[0,0] for x in refine['records'])
result={'videos':rows,'geometry_screen':screen,'refinement_verified':True,
 'limits':'Decode and pixel checks cannot establish scientific accuracy or human artistic approval.'}
(v/'validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('PASS',len(rows),'videos and refined geometry screen')
