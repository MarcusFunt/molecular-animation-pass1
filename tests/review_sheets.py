"""Create consecutive-frame contact sheets and basic image statistics."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops,ImageStat
import json
P=Path(r'D:\projects\molecular-animation\pass1')
out=P/'reports'/'review_sheets';out.mkdir(exist_ok=True)
counts={'workbench':24,'adk_morph':24,'openmm_trajectory':10,'proteinblender_domain':24,
 'proteinblender_morphset':24,'nodebpy_animation':24,'mechanical_cycle':96,'chignolin_folding':24,
 'f03_trajectory':24,'F04':24,'molstories_viewer':24,'simularium_viewer':24}
counts.update({'amadeus_hinge':24,'amadeus_morph':24,'amadeus_f03':24,'amadeus_cycle':96})
report={}
for name,n in counts.items():
 folder=P/'renders'/name
 files=[folder/f'frame_{i:04d}.png' for i in range(1,n+1)]
 frames=[];diff=[];last=None
 for f in files:
  with Image.open(f) as im: a=im.convert('RGB')
  frames.append(a)
  if last is not None:diff.append(sum(ImageStat.Stat(ImageChops.difference(a,last)).mean)/3)
  last=a
 w,h=(240,135) if n>24 else (320,180)
 cols=8 if n>24 else 4;rows=(n+cols-1)//cols
 sheet=Image.new('RGB',(cols*w,rows*(h+20)),(24,24,24));draw=ImageDraw.Draw(sheet)
 for k,im in enumerate(frames):
  x=(k%cols)*w;y=(k//cols)*(h+20)
  sheet.paste(im.resize((w,h)),(x,y+20));draw.text((x+4,y+3),f'{name} {k+1:04d}',fill='white')
 sheet.save(out/f'{name}.png')
 report[name]={'frames':n,'resolution':list(frames[0].size),'adjacent_mean_pixel_change_min':min(diff),
  'adjacent_mean_pixel_change_max':max(diff),'identical_adjacent_pairs':sum(x==0 for x in diff)}
(P/'reports'/'frame-review-metrics.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))