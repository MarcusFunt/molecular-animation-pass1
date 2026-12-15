from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]
src=root/'renders/molecular_benchmark/CYCLES'
out=root/'renders/molecular_benchmark/CYCLES_review'
out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.color_depth='8'
files=sorted(src.glob('*.exr'))
assert len(files)==3
for f in files:
    image=bpy.data.images.load(str(f),check_existing=False)
    image.save_render(str(out/(f.stem+'.png')),scene=scene)
    bpy.data.images.remove(image)
print('Converted 3 linear EXR frames with AgX to review PNGs',out)
