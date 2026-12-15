from pathlib import Path
from PIL import Image,ImageDraw,ImageOps

root=Path(__file__).resolve().parents[1]
out=root/'reports/visual_review'
out.mkdir(parents=True,exist_ok=True)
run=root/'runs/20261215-115735'
sources=[('adk_relaxed','renders/adk_relaxed'),('folding','renders/chignolin_folding'),('motor_cycle','renders/mechanical_cycle'),
 ('adk_transition','renders/adk_morph'),('deposited_trajectory','renders/f03_trajectory'),
 ('proteinblender_domain','renders/proteinblender_domain'),('proteinblender_morph','renders/proteinblender_morphset'),
 ('fixture_motor','renders/F04'),('nodebpy','renders/nodebpy_animation'),
 ('openmm','renders/openmm_trajectory'),('workbench','renders/workbench'),
 ('simularium_viewer','renders/simularium_viewer'),('molstories_viewer','renders/molstories_viewer'),
 ('amadeus','runs/20261215-115735/amadeus-frames'),
 ('benchmark_workbench','renders/molecular_benchmark/BLENDER_WORKBENCH'),
 ('benchmark_eevee','renders/molecular_benchmark/BLENDER_EEVEE'),
 ('benchmark_cycles','renders/molecular_benchmark/CYCLES_review'),
 ('production_segment','renders/molecular_production_segment/CYCLES_review')]
for name,folder in sources:
    files=sorted(p for p in (root/folder).glob('*') if p.suffix.lower() in ('.png','.jpg'))
    if not files:
        print('missing',name,folder)
        continue
    canvas=Image.new('RGB',(640,390),'#161c25'); d=ImageDraw.Draw(canvas)
    d.text((12,8),name,fill='white')
    for j,i in enumerate([0,(len(files)-1)//3,2*(len(files)-1)//3,len(files)-1]):
        im=Image.open(files[i]).convert('RGB')
        im=ImageOps.contain(im,(300,160))
        x=10+(j%2)*315; y=30+(j//2)*178
        canvas.paste(im,(x+(300-im.width)//2,y+(160-im.height)//2))
        d.text((x,y+160),f'{i+1}/{len(files)}',fill='#aab9cf')
    canvas.save(out/(name+'.png'))
for name,path in [('gala','renders/gala_annotated.png'),('gala_membrane','renders/gala_membrane.png'),('chimerax','renders/chimerax-aligned.png')]:
    im=Image.open(root/path).convert('RGB')
    im.thumbnail((640,400))
    im.save(out/(name+'.png'))
print('Visual review sheets:',out)
