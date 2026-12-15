import bpy,sys,json,numpy as np
from pathlib import Path
p=Path(r'D:\projects\molecular-animation\pass1')
bpy.ops.preferences.addon_enable(module='bl_ext.pass1local.proteinblender')
from bl_ext.pass1local.proteinblender.core import morphsets
manager=sys.modules['bl_ext.pass1local.proteinblender.utils.scene_manager'].ProteinBlenderScene.get_instance()
file=p/'repositories/ProteinBlender/tests/data/1d3z.pdb.gz'
assert file.exists(),str(file)
r=bpy.ops.molecule.import_local('EXEC_DEFAULT',filepath=str(file),identifier_override='ensemble',style_override='spheres')
assert r=={'FINISHED'},r
m=manager.molecules['ensemble']
models=m.object.pb_conformations.states
print('states',len(models));assert len(models)>=7
root=morphsets.create(bpy.context,'Pass1Morph')
res=bpy.ops.proteinblender.add_morph(morphset_id=root[morphsets.TAG],name='Transition',source='ensemble',
 model=models[0].uid,end_model=models[6].uid,start_name='State1',end_name='State7')
assert res=={'FINISHED'},res
morph=next(x for x in morphsets.morphs(bpy.context.scene,root) if x.name=='Transition')
def row(index):
 return dict(visible=True,show_visibility=False,members=[],set_name=morph.parent.name,
  name=morph.name,morph_id=morph[morphsets.MORPH],use_morph=True,state=morphsets.states(morph)[index]['uid'])
assert bpy.ops.proteinblender.create_keyframe(frame_number=1,morph_items=[row(0)])=={'FINISHED'}
assert bpy.ops.proteinblender.create_keyframe(frame_number=24,morph_items=[row(-1)])=={'FINISHED'}
states=morphsets.states(morph)
start,end=[morphsets._coordinates(s['members'][0]['mesh']) for s in (states[0],states[-1])]
diff=float(np.max(np.abs(end-start)));assert diff>0.001
bpy.ops.wm.save_as_mainfile(filepath=str(p/'tests/proteinblender_morphset.blend'))
print('PASS: source experimental NMR ensemble 1D3Z; max_endpoint_delta_blender_units',diff)
