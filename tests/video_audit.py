"""Decode and inspect every review video in the selected run."""
from pathlib import Path
import json,subprocess,shutil,sys,math
P=Path(__file__).resolve().parents[1];run=Path(sys.argv[1])
ff=shutil.which('ffmpeg');probe=shutil.which('ffprobe')
out={}
for f in sorted((run/'videos').glob('*.mp4')):
 data=json.loads(subprocess.check_output([probe,'-v','error','-show_streams','-show_format','-of','json',str(f)]))
 streams=data['streams'];v=[s for s in streams if s['codec_type']=='video']
 assert len(v)==1 and not any(s['codec_type']=='audio' for s in streams),f
 v=v[0];a,b=map(int,v['avg_frame_rate'].split('/'));fps=a/b
 n=int(v['nb_frames']);duration=float(data['format']['duration'])
 assert fps>0 and n>=2 and abs(duration-n/fps)<=1/fps+.002,(f,n,fps,duration)
 hashes=subprocess.check_output([ff,'-v','error','-i',str(f),'-map','0:v:0','-f','framemd5','-']).decode()
 h=[l.rsplit(',',1)[-1].strip() for l in hashes.splitlines() if l and not l.startswith('#')]
 assert len(h)==n and len(set(h))>1,(f,len(h),n)
 out[f.name]={'codec':v['codec_name'],'width':v['width'],'height':v['height'],'fps':fps,
   'frames':n,'duration_s':duration,'unique_decoded_frames':len(set(h)),'audio_streams':0}
assert len(out)>=15,len(out)
(P/'reports/video-audit.json').write_text(json.dumps(out,indent=2))
print('Verified',len(out),'videos')
