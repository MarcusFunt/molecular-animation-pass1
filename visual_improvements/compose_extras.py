"""Compose rotor and membrane diagnostics, plus a matched-render comparison sheet."""
import sys,json,subprocess,shutil
from pathlib import Path
from PIL import Image,ImageDraw
from compose import txt,wrap,graph,bg,panel,ink,muted,colors,W,H,a,base
out=base/'deliverables';out.mkdir(exist_ok=True)
def canvas(img,title,kicker,number):
    c=Image.new('RGB',(W,H),bg);c.paste(img.convert('RGB').resize((960,540)),(0,86))
    d=ImageDraw.Draw(c);d.rectangle((960,86,1279,625),fill=panel)
    txt(d,(24,9),kicker,15,'#68d7cb',True);txt(d,(24,32),title,28,ink,True)
    txt(d,(1063,28),number,24,ink,True)
    return c,d
r=base/'runs/rotor'
if r.exists():
    meta=json.loads((r/'rig.json').read_text(encoding='utf-8'));dist=meta['distances']
    cmd=[shutil.which('ffmpeg'),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
        '-s',f'{W}x{H}','-r','24','-i','-','-an','-c:v','libx264','-preset','medium',
        '-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'rotor_contact.mp4')]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    sheet=Image.new('RGB',(W*3//2,H//2),bg)
    for i in range(96):
        im=Image.open(r/f'frame_{i+1:04d}.png')
        c,d=canvas(im,'Schematic · rotary contact','ILLUSTRATIVE GEOMETRY  /  TWO PERIODS',f'{i+1:02d} / 96')
        phase=i%48
        txt(d,(984,105),'Cycle phase',19,ink,True)
        txt(d,(984,140),'Contact' if phase==0 else 'Departure' if phase<24 else 'Approach',24,'#65d8ca',True)
        txt(d,(984,204),'Center distance',19,ink,True)
        vals=dist[:48]+[dist[0]]
        graph(d,(989,250,1252,370),[(vals,'#21c4b5')],phase*46/48,0,max(vals)*1.05,('0°','360°'),.48)
        txt(d,(984,412),f'{dist[i]:.3f} units',24,ink,True)
        wrap(d,(984,456),'Gray line: sum of contact radii. Tangency occurs at the period boundary.',270,17)
        d.rectangle((0,626,W,H),fill=panel)
        txt(d,(24,635),'Fixed axis  •  phase ticks every 30°  •  two 48-frame periods',19,ink,True)
        txt(d,(24,664),'Schematic contact geometry. No molecular force, chemistry or motor mechanism is modeled.',17,muted)
        d.rectangle((0,620,int(W*(i+1)/96),625),fill='#21c4b5')
        if i in (0,24,47):
            sheet.paste(c.resize((W//2,H//2),Image.Resampling.LANCZOS),((0,24,47).index(i)*W//2,0))
        proc.stdin.write(c.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('Rotor encode failed')
    sheet.save(out/'rotor_contact_sheet.png')
for name in ('context','cutaway'):
    f=base/'membrane'/f'{name}.png'
    if not f.exists():continue
    c,d=canvas(Image.open(f),'Gala · membrane '+name,'SCHEMATIC MEMBRANE  /  1C3W',name.upper())
    txt(d,(984,105),'Scene context',19,ink,True)
    wrap(d,(984,145),'Protein orientation is inferred. Lipids are procedural schematic objects.',265,17)
    wrap(d,(984,285),'The cutaway removes foreground lipid instances in a viewing window.' if name=='cutaway'
         else 'Full membrane context with a muted lipid palette.',265,17)
    d.rectangle((0,626,W,H),fill=panel)
    txt(d,(24,635),'1C3W  •  schematic lipid bilayer',19,ink,True)
    txt(d,(24,664),'The window is a display convention. It does not represent a physical membrane defect.',17,muted)
    c.save(out/f'membrane_{name}.png')

b=base/'benchmark'
if (b/'benchmark.json').exists():
    meta=json.loads((b/'benchmark.json').read_text(encoding='utf-8'))
    names=['BLENDER_WORKBENCH','BLENDER_EEVEE','CYCLES']
    c=Image.new('RGB',(2880,650),bg);d=ImageDraw.Draw(c)
    for j,n in enumerate(names):
        im=Image.open(b/n/'frame_0017.png').convert('RGB');c.paste(im,(j*960,90))
        t=meta['engines'][n]['warm_median_s']
        txt(d,(j*960+24,12),n,28,ink,True)
        txt(d,(j*960+24,50),f'960 × 540  |  frame 17  |  warm median {t:.3f} s',19,muted)
    c.save(out/'matched_renderers.png')
