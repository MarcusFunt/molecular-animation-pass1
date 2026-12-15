from pathlib import Path
import base64,sys
run=Path(__file__).resolve().parents[1]/'runs/20261215-115735'
out=run/'review_transport';out.mkdir(exist_ok=True)
for f in (run/'videos').glob('*.mp4'):
 with (out/(f.name+'.b64')).open('wb') as dst:
  with f.open('rb') as src:
   while chunk:=src.read(3072):dst.write(base64.b64encode(chunk)+b'\n')
print('Prepared review copies',len(list(out.glob('*.b64'))))
