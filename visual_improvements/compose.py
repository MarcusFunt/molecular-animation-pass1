"""Add source-aware review graphics to independently rendered diagnostic scenes."""
import argparse,json,subprocess,shutil,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np

ap=argparse.ArgumentParser()
ap.add_argument('--base',type=Path,required=True)
ap.add_argument('--only',default='all')
a=ap.parse_args();base=a.base
data=json.loads((base/'data/display.json').read_text(encoding='utf-8'))
out=base/'deliverables';out.mkdir(exist_ok=True)
W,H=1280,720
bg='#101b28';panel='#172535';ink='#f2f5fa';muted='#a9bacc'
colors=['#507fae','#21c4b5','#ffae38','#ef5388']
fontdir=Path('C:/Windows/Fonts')
def font(size,bold=False):
    for p in (fontdir/('segoeuib.ttf' if bold else 'segoeui.ttf'),
              Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')):
        if p.exists():return ImageFont.truetype(str(p),size)
    return ImageFont.load_default(size=size)
F={n:font(n) for n in (15,17,19,21,24,28,34)}
B={n:font(n,True) for n in (15,17,19,21,24,28,34)}
def txt(d,xy,s,size=19,fill=ink,bold=False):
    d.text(xy,str(s),font=(B if bold else F)[size],fill=fill)
def wrap(d,xy,s,width,size=17,fill=muted):
    x,y=xy
    words=str(s).split();line=''
    for word in words:
        trial=(line+' '+word).strip()
        if line and d.textlength(trial,font=F[size])>width:
            txt(d,(x,y),line,size,fill);y+=size+5;line=word
        else:line=trial
    if line:txt(d,(x,y),line,size,fill);y+=size+5
    return y
def graph(d,box,series,idx,lo,hi,labels,reference=None):
    x,y,r,b=box
    for k in range(5):
        yy=y+(b-y)*k/4
        d.line((x,yy,r,yy),fill='#344559',width=1)
    def pt(i,v,n):return (x+(r-x)*i/max(1,n-1),b-(b-y)*(v-lo)/max(1e-8,hi-lo))
    if reference is not None:
        yy=pt(0,reference,2)[1];d.line((x,yy,r,yy),fill=muted,width=1)
    for vals,col in series:
        points=[pt(i,v,len(vals)) for i,v in enumerate(vals)]
        if len(points)>1:d.line(points,fill=col,width=3)
    xx=x+(r-x)*idx/46
    d.line((xx,y,xx,b),fill=ink,width=1)
    txt(d,(x,b+6),labels[0],15,muted)
    txt(d,(r-d.textlength(labels[1],font=F[15]),b+6),labels[1],15,muted)
def legend(d,y,entries):
    for label,col in entries:
        d.rounded_rectangle((984,y+5,998,y+19),radius=3,fill=col)
        txt(d,(1007,y),label,17);y+=27
    return y
titles={
 'constrained':('AdK · constrained interpolation','MODELLED PATH  /  EXPERIMENTAL ENDPOINTS'),
 'linear':('AdK · linear interpolation','GEOMETRY DIAGNOSTIC  /  MODELLED PATH'),
 'f03':('AdK · deposited transition path','ORDERED SIMULATION  /  DIMS SAMPLES'),
 'prody':('Ubiquitin · ANM mode 1','MODELLED COLLECTIVE MOTION  /  PRODY'),
 'openmm':('Ubiquitin · short OpenMM trajectory','ORDERED SIMULATION  /  AMPLIFIED DISPLAY'),
 'assembly':('ATP synthase · assembly view','STATIC STRUCTURE  /  CAMERA ORBIT'),
 'rig':('ProteinBlender · controller test','ILLUSTRATIVE RIG  /  SAVED CONTROLLER TRANSFORMS'),
 'fold':('Chignolin · sampled folding event','ORDERED SIMULATION  /  CHRONOLOGICAL SAMPLES')}
def frame(kind,folder,i):
    im=Image.open(folder/f'frame_{i+1:04d}.png').convert('RGB')
    assert im.size==(960,540)
    canvas=Image.new('RGB',(W,H),bg);canvas.paste(im,(0,86))
    d=ImageDraw.Draw(canvas);d.rectangle((960,86,1279,625),fill=panel)
    title,kicker=titles[kind]
    txt(d,(24,9),kicker,15,'#68d7cb',True);txt(d,(24,32),title,28,ink,True)
    txt(d,(1063,28),f'{i+1:02d} / 47',24,ink,True)
    txt(d,(984,100),'Source & checks',21,ink,True)
    if kind in ('constrained','linear'):
        txt(d,(984,136),'Domain colors',17,muted)
        legend(d,163,[('Core',colors[0]),('NMP',colors[1]),('LID',colors[2]),('Boundary ±1',colors[3])])
        txt(d,(984,282),'Backbone bond (Å)',19,ink,True)
        txt(d,(984,310),data['bond'].replace('–','/'),17,muted)
        v=data['metrics'][kind]['selected_bond_A']
        both=[x for k in ('linear','constrained') for x in data['metrics'][k]['selected_bond_A']]
        ref=data['bond_reference_A']
        lo=min(min(both),ref)*.9;hi=max(max(both),ref)*1.1
        graph(d,(989,350,1252,455),[(data['metrics']['linear']['selected_bond_A'],'#ffae38'),
              (data['metrics']['constrained']['selected_bond_A'],'#21c4b5')],i,lo,hi,('0','1'),ref)
        txt(d,(984,491),f'{v[i]:.3f} Å',24,ink,True)
        wrap(d,(984,525),'Gold: linear. Teal: constrained. Gray: start length.',270,17)
        foot='4AKE A → 1AKE A  •  fixed camera  •  Cα display trace'
        detail='Modeled interpolation. Bond trace uses heavy-atom coordinates. No biological pathway is established.'
        progress=f'Path {i+1} / 47'
    elif kind=='f03':
        txt(d,(984,138),'Domain colors',17,muted)
        legend(d,168,[('Core',colors[0]),('NMP',colors[1]),('LID',colors[2]),('Boundary ±1',colors[3])])
        idx=i//2;frames=data['f03']['source_frames']
        txt(d,(984,300),'Source frame',19,ink,True)
        label=str(frames[idx]) if i%2==0 else f'{frames[idx]} → {frames[idx+1]}'
        txt(d,(984,332),label,24,ink,True)
        wrap(d,(984,380),'Core aligned to the first sample. Intermediate display frames interpolate the sampled coordinates.',265,17)
        foot='DIMS  •  98 readable source frames  •  24 ordered samples'
        detail='Source indices are zero-based. The DIMS path does not establish an equilibrium rate.'
        progress=f'Sample {i/2:.1f} / 23'
    elif kind=='prody':
        txt(d,(984,139),'Mode 1',21,ink,True)
        txt(d,(984,180),'3 Å maximum',19,'#65d8ca',True)
        wrap(d,(984,232),'The ANM eigenvector is scaled to a 3 Å maximum displacement and oscillated for display.',265,17)
        foot='1UBQ  •  elastic-network normal mode  •  one display period'
        detail='Amplitude and timing are illustrative. A normal mode does not establish a biological mechanism.'
        progress=f'Phase {i*360/46:.0f}°'
    elif kind=='openmm':
        txt(d,(984,139),'Actual Cα RMSD (Å)',19,ink,True)
        vals=data['openmm']['rmsd_A']
        graph(d,(989,200,1252,315),[(vals,'#21c4b5')],i,0,max(vals)*1.1,('0.02 ps','0.20 ps'))
        txt(d,(984,363),'5× displacement',19,'#ffae38',True)
        wrap(d,(984,410),'The graph uses unscaled, aligned coordinates. The display interpolates ten source frames.',265,17)
        foot='OpenMM  •  CUDA ubiquitin test  •  100 steps / 0.2 ps'
        detail='Cα displacements amplified 5× for visibility. Timing is stretched for review.'
        progress=f'Source {i*9/46:.1f} / 9'
    elif kind=='assembly':
        txt(d,(984,139),'4,999 Cα sites',21,ink,True)
        wrap(d,(984,190),'The source selection is colored by chain. Colors repeat across chains.',265,17)
        txt(d,(984,340),'Camera angle',19,ink,True)
        txt(d,(984,375),f'{i*90/46:.0f}°',24,'#65d8ca',True)
        wrap(d,(984,435),'The assembly is static. This view tests framing and scene size.',265,17)
        foot='8H9T assembly 1  •  selected Cα sites  •  camera orbit'
        detail='No rotation cycle, proton transfer or ATP synthesis is modeled.'
        progress=f'Frame {i+1} / 47'
    elif kind=='rig':
        projection=folder/'pivot-projection.json'
        if projection.exists():
            for n,(x,y) in enumerate(json.loads(projection.read_text(encoding='utf-8'))):
                px=max(8,min(940,int(x*960)));py=max(95,min(615,int(86+(1-y)*540)))
                lx=max(5,min(910,px+18));ly=max(90,min(596,py+(-24 if n==0 else 12)))
                d.line((px,py,lx+12,ly+9),fill=colors[3],width=2)
                d.rounded_rectangle((lx,ly,lx+38,ly+22),radius=4,fill=panel,outline=colors[3],width=1)
                txt(d,(lx+4,ly+2),f'P{n+1}',15,ink,True)
        txt(d,(984,139),'Controller selections',19,ink,True)
        legend(d,170,[('Fixed 60–214',colors[0]),('Controller 2',colors[1]),
                      ('Controller 1',colors[2]),('Pivot',colors[3])])
        txt(d,(984,274),'Cα boundary distance (Å)',19,ink,True)
        xyz=np.array(data['rig']['xyz'])
        ids=data['rig']['residue']
        series=[np.linalg.norm(xyz[:,ids.index(r)]-xyz[:,ids.index(r+1)],axis=1).tolist() for r in (29,59)]
        low=min(map(min,series))*.9;high=max(map(max,series))*1.1
        graph(d,(989,322,1252,430),[(series[0],colors[2]),(series[1],colors[1])],i,low,high,('1','24'))
        txt(d,(984,465),f'{series[0][i]:.2f} / {series[1][i]:.2f} Å',19,ink,True)
        wrap(d,(984,505),'Gold 29–30. Teal 59–60. Boundaries are unconstrained.',265,17)
        foot='4AKE  •  controller 1: residues 1–29  •  controller 2: 30–59'
        detail='Independent illustrative rotations. Pink markers show controller pivots. The trace is a display reconstruction.'
        progress=f'Frame {i+1} / 47'
    else:
        f=data['fold'];idx=i//2;t=(i%2)/2
        q=np.array(f['xyz'][idx]) if not t else (np.array(f['xyz'][idx])+np.array(f['xyz'][idx+1]))/2
        pairs=f['contact_pairs'];state=[np.linalg.norm(q[x]-q[y])<8 for x,y in pairs]
        txt(d,(984,139),'Native contacts',19,ink,True)
        txt(d,(984,168),f'{sum(state)} / {len(state)}',24,'#65d8ca',True)
        txt(d,(984,188),'Cα site indices',15,muted)
        # Upper triangle shows only reference pairs; color means currently satisfied.
        n=len(q);cell=20;ox=995;oy=214
        for y in range(n):
            for x in range(n):
                d.rectangle((ox+x*cell,oy+y*cell,ox+x*cell+cell-2,oy+y*cell+cell-2),fill='#26384b')
        for k in range(n):
            txt(d,(ox+k*cell+3,oy-18),str(k+1),15,muted)
            txt(d,(ox-16,oy+k*cell),str(k+1),15,muted)
        for (x,y),ok in zip(pairs,state):
            d.rectangle((ox+x*cell,oy+y*cell,ox+x*cell+cell-2,oy+y*cell+cell-2),
                        fill='#21c4b5' if ok else '#704657')
        wrap(d,(984,435),'Teal: native pair <8 Å. Rose: reference pair open. Sequence separation ≥3.',270,17)
        time=f['time_ps'][idx] if not t else (f['time_ps'][idx]+f['time_ps'][idx+1])/2
        txt(d,(984,548),f'{time/1000:.2f} ns',21,ink,True)
        foot='5AWL reference  •  Cα trace  •  bead color follows sequence'
        detail='One selected MD segment. Intermediate display frames are interpolated; the contact map uses Cα distances.'
        progress=f'Sample {i/2:.1f} / 23'
    d.rectangle((0,626,W,H),fill=panel)
    txt(d,(24,635),foot,19,ink,True);txt(d,(24,664),detail,17,muted)
    txt(d,(1090,687),progress,15,muted)
    d.rectangle((0,620,int(W*(i+1)/47),625),fill='#21c4b5')
    return canvas

def encode(kind,folder,name):
    ff=shutil.which('ffmpeg')
    if not ff:raise RuntimeError('ffmpeg unavailable')
    dest=out/(name+'.mp4')
    cmd=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
         '-r','24','-i','-','-an','-c:v','libx264','-preset','medium','-crf','17',
         '-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    sheet=Image.new('RGB',(W*3//2,H//2),'#101b28')
    try:
        for i in range(47):
            im=frame(kind,folder,i)
            sheet_indices=(0,12,35) if kind=='prody' else (0,23,46)
            if i in sheet_indices:
                col=sheet_indices.index(i)
                sheet.paste(im.resize((W//2,H//2),Image.Resampling.LANCZOS),(col*W//2,0))
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('ffmpeg failed')
    except BaseException:
        proc.kill();proc.wait();raise
    sheet.save(out/(name+'_sheet.png'))
    print('Encoded',dest,flush=True)
if __name__=='__main__':
    items=[('constrained','adk_constrained','constrained'),('linear','adk_linear','linear'),
           ('f03','adk_dims','f03'),('fold','chignolin','fold'),
           ('constrained','adk_constrained_side','constrained_side'),('f03','adk_dims_side','f03_side'),
           ('rig','proteinblender_controllers','rig'),('prody','prody_mode','prody'),
           ('openmm','openmm_amplified','openmm'),('assembly','assembly_orbit','assembly')]
    for kind,name,view in items:
        if a.only=='all' or view in a.only.split(','):
            encode(kind,base/'runs'/view,name)
