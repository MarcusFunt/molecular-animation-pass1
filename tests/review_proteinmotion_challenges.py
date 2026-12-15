from pathlib import Path
import subprocess,shutil,json
from PIL import Image,ImageDraw
P=Path(r'D:\projects\molecular-animation\pass1')
out=P/'reports/visual_review'
for name,n in [('proteinmotion_f03',24),('proteinmotion_hinge',24),('proteinmotion_cycle',96)]:
    inds=sorted(set(round(i*(n-1)/5) for i in range(6)))
    expr='+'.join(f'eq(n\\,{i})' for i in inds)
    cmd=[shutil.which('ffmpeg') or 'ffmpeg','-v','error','-i',str(P/'renders'/(name+'.mp4')),
         '-vf',f'select={expr},scale=320:180','-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-']
    raw=subprocess.check_output(cmd)
    size=320*180*3
    assert len(raw)==len(inds)*size,(name,len(raw))
    sheet=Image.new('RGB',(960,400),(24,24,24));d=ImageDraw.Draw(sheet)
    for k,i in enumerate(inds):
        x=(k%3)*320;y=(k//3)*200
        sheet.paste(Image.frombytes('RGB',(320,180),raw[k*size:(k+1)*size]),(x,y+20))
        d.text((x+4,y+3),f'{name} frame {i+1}',fill='white')
    sheet.save(out/(name+'.png'))
print('ProteinMotion challenge sheets written')
