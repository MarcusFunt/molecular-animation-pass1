from pathlib import Path
import subprocess,shutil,json
P=Path(__file__).resolve().parents[1]
ff=shutil.which('ffmpeg');probe=shutil.which('ffprobe')
src=P/'renders/workbench/frame_%04d.png'
out=P/'renders/workbench_lossless.mkv'
def run(args):return subprocess.check_output([str(x) for x in args],stderr=subprocess.PIPE)
subprocess.run([ff,'-v','error','-y','-framerate','24','-i',str(src),'-frames:v','24',
                '-c:v','ffv1','-pix_fmt','bgr0','-an',str(out)],check=True)
meta=json.loads(run([probe,'-v','error','-show_streams','-of','json',out]))
assert len(meta['streams'])==1 and meta['streams'][0]['codec_name']=='ffv1'
def hashes(args):
 text=run([ff,'-v','error',*args,'-pix_fmt','rgb24','-f','framemd5','-']).decode()
 return [line.rsplit(',',1)[-1].strip() for line in text.splitlines() if not line.startswith('#') and line.strip()]
a=hashes(['-framerate','24','-i',src,'-frames:v','24'])
b=hashes(['-i',out])
assert len(a)==len(b)==24 and a==b, 'Lossless decoded pixels differ'
result={'codec':'ffv1','frames':len(b),'fps':meta['streams'][0]['avg_frame_rate'],
        'audio_streams':0,'rgb_frame_hashes_equal':True,'output':str(out)}
(P/'reports/lossless-encode.json').write_text(json.dumps(result,indent=2));print(result)
