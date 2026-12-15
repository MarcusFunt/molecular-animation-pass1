"""Label an orthographic CA trace using coordinates exported by ChimeraX."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path(r'D:\projects\molecular-animation\pass1')
d=json.loads((P/'reports'/'chimerax-alignment.json').read_text())
rows=d['ca_pairs'];a=np.array([r['open'] for r in rows]);b=np.array([r['closed'] for r in rows])
assert len(a)>100 and np.isfinite(a).all() and np.isfinite(b).all()
allp=np.concatenate((a,b));center=allp.mean(0)
_,_,v=np.linalg.svd(allp-center,full_matrices=False)
xy=(allp-center)@v[:2].T
lo=xy.min(0);hi=xy.max(0);mid=(lo+hi)/2
W,H,S=1100,760,2
scale=min(920/(hi[0]-lo[0]),530/(hi[1]-lo[1]))
xy=(xy-mid)*scale
xy[:,0]+=W/2;xy[:,1]=H/2+35-xy[:,1]
im=Image.new('RGB',(W*S,H*S),(19,26,38));draw=ImageDraw.Draw(im)
def font(size):
 try:return ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf',size*S)
 except OSError:return ImageFont.load_default()
def pos(z):return tuple(float(v*S) for v in z)
for coords,col in [(xy[:len(a)],(69,158,201)),(xy[len(a):],(229,152,67))]:
 for i in range(len(rows)-1):
  if rows[i+1]['residue']==rows[i]['residue']+1:
   draw.line([pos(coords[i]),pos(coords[i+1])],fill=col,width=4*S)
draw.text((35*S,20*S),'Adenylate kinase | ChimeraX superposition',font=font(30),fill='white')
draw.text((35*S,65*S),f"Matched CA: {d['matched_ca']}  |  All-pair RMSD: {d['rmsd_all_matched_ca_A']:.2f} Å",font=font(20),fill=(205,216,231))
draw.text((35*S,710*S),'4AKE open',font=font(21),fill=(69,158,201))
draw.text((220*S,710*S),'1AKE closed',font=font(21),fill=(229,152,67))
draw.text((460*S,710*S),'CA traces • orthographic projection',font=font(18),fill=(205,216,231))
im.resize((W,H),Image.Resampling.LANCZOS).save(P/'renders'/'chimerax-aligned.png')
print('PASS labelled comparison from ChimeraX coordinates')
